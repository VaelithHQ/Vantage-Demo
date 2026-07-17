"""
FastAPI backend for the Business Health Scanner.

Deliberately stateless: each request carries its own files (or asks for
the bundled sample dataset), gets analyzed synchronously, and returns the
full metrics payload. No database, no session store — this is a portfolio
/ single-analysis tool, not a multi-tenant SaaS, so statelessness keeps
the surface area honest about what it actually is.

DEMO_MODE: when the DEMO_MODE environment variable is set to a truthy
value, this API refuses to process any uploaded file and only ever serves
the bundled sample dataset — regardless of what the frontend sends. This
is enforced here, server-side, on purpose: hiding the upload button in the
UI isn't a real restriction, since anyone can still call the API directly
with curl/Postman.

This file also has two hardening measures that matter specifically because
this instance is meant to sit publicly embedded on a marketing site, where
DEMO_MODE alone doesn't cover everything:

- A simple in-memory rate limiter on the two expensive endpoints. DEMO_MODE
  stops someone from uploading real data, but it does nothing to stop
  someone from hammering /api/analyze?use_sample=true thousands of times a
  minute — each call re-runs the full pipeline and, for the PDF endpoint,
  regenerates a PDF from scratch. That's real CPU/hosting cost with zero
  cost to the caller.
- A request body size cap, checked before any file parsing happens, so a
  deliberately huge upload gets rejected on Content-Length alone rather
  than the server first buffering all of it just to then reject it in
  DEMO_MODE.

Neither of these is a substitute for putting this behind a reverse proxy /
CDN with its own rate limiting (Cloudflare, your host's built-in limits,
etc.) if this gets meaningful public traffic — they're a reasonable
in-process baseline, not a complete answer.
"""
import io
import os
import sys
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.analysis.pdf_report import build_pdf
from src.etl.extract import MissingTableError
from src.etl.pipeline import run_pipeline

# This is the dedicated demo-repo copy: DEMO_MODE defaults to true (locked)
# so it fails safe even if no environment variable is configured at all on
# whatever host this ends up deployed to. Set DEMO_MODE=false explicitly if
# you ever repurpose this specific copy for full functionality.
DEMO_MODE = os.getenv("DEMO_MODE", "true").strip().lower() in ("1", "true", "yes")

DEMO_UPLOAD_BLOCKED_MESSAGE = (
    "This is a public demo instance — it only runs on the bundled sample "
    "dataset. Uploading your own data isn't available here."
)

# Comma-separated list of allowed origins, e.g. "https://vaelith.com,https://www.vaelith.com".
# Defaults to "*" (any origin) for ease of local dev / initial deployment —
# tighten this to your real domain(s) once the company site's URL is final.
_origins_env = os.getenv("ALLOWED_ORIGINS", "*")
ALLOWED_ORIGINS = ["*"] if _origins_env.strip() == "*" else [o.strip() for o in _origins_env.split(",")]

MAX_REQUEST_BODY_BYTES = 5 * 1024 * 1024  # 5 MB — generous for the real xlsx files, tight for abuse
RATE_LIMIT_MAX_REQUESTS = 10
RATE_LIMIT_WINDOW_SECONDS = 60

app = FastAPI(
    title="Vaelith Business Health Scanner API",
    description="Pure data-engineering + BI backend: ETL, KPIs, RFM segmentation, "
                 "and a templated executive summary. No ML, no predictions.",
    version="1.0.0",
)

# No cookies/sessions/auth anywhere in this API, so credentialed CORS isn't
# needed — and mixing allow_credentials=True with a wildcard origin is
# invalid per the CORS spec anyway (browsers reject that combination).
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def limit_request_body_size(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) > MAX_REQUEST_BODY_BYTES:
                return JSONResponse(
                    status_code=413,
                    content={"detail": f"Request body too large (max {MAX_REQUEST_BODY_BYTES // (1024 * 1024)}MB)."},
                )
        except ValueError:
            pass
    return await call_next(request)


class _RateLimiter:
    """Minimal in-memory fixed-window rate limiter, keyed by client IP.

    Deliberately simple and dependency-free: good enough as a baseline for
    a small public demo box, not meant to replace real infrastructure-level
    rate limiting under real traffic.
    """

    def __init__(self, max_requests: int, window_seconds: float):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque] = defaultdict(deque)

    def check(self, key: str) -> bool:
        now = time.monotonic()
        hits = self._hits[key]
        while hits and now - hits[0] > self.window_seconds:
            hits.popleft()
        if len(hits) >= self.max_requests:
            return False
        hits.append(now)
        return True


_rate_limiter = _RateLimiter(RATE_LIMIT_MAX_REQUESTS, RATE_LIMIT_WINDOW_SECONDS)


def _client_key(request: Request) -> str:
    # Trust X-Forwarded-For if present (typical behind a proxy/host like
    # Render/Railway/Vercel); fall back to the direct client host otherwise.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _enforce_rate_limit(request: Request) -> None:
    if not _rate_limiter.check(_client_key(request)):
        raise HTTPException(
            status_code=429,
            detail=f"Too many requests — max {RATE_LIMIT_MAX_REQUESTS} per {RATE_LIMIT_WINDOW_SECONDS}s. Try again shortly.",
        )


def _files_to_dict(files: list[UploadFile]) -> dict:
    out = {}
    for f in files:
        content = f.file.read()
        buf = io.BytesIO(content)
        buf.name = f.filename
        out[f.filename] = buf
    return out


def _any_file_provided(*files: Optional[UploadFile]) -> bool:
    return any(f is not None for f in files)


@app.get("/api/health")
def health():
    return {"status": "ok", "demo_mode": DEMO_MODE}


@app.post("/api/analyze")
async def analyze(
    request: Request,
    orders: Optional[UploadFile] = File(None),
    order_items: Optional[UploadFile] = File(None),
    order_payments: Optional[UploadFile] = File(None),
    products: Optional[UploadFile] = File(None),
    customers: Optional[UploadFile] = File(None),
    category_translation: Optional[UploadFile] = File(None),
    use_sample: bool = False,
):
    """
    Runs the full pipeline and returns the metrics payload the frontend renders.
    Either set use_sample=true, or supply the five required files (orders,
    order_items, order_payments, products, customers); category_translation
    is optional and improves category labels if provided.
    """
    _enforce_rate_limit(request)

    all_files = (orders, order_items, order_payments, products, customers, category_translation)

    if DEMO_MODE:
        if _any_file_provided(*all_files):
            raise HTTPException(status_code=403, detail=DEMO_UPLOAD_BLOCKED_MESSAGE)
        # Demo mode always serves the sample dataset, regardless of use_sample.
        try:
            return run_pipeline(source=None, source_label="Sample dataset (demo)")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to process sample dataset: {e}")

    if use_sample:
        try:
            return run_pipeline(source=None, source_label="Sample dataset (demo)")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to process sample dataset: {e}")

    required = {"orders": orders, "order_items": order_items, "order_payments": order_payments,
                "products": products, "customers": customers}
    missing = [name for name, f in required.items() if f is None]
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required file(s): {missing}. "
                   f"Or set use_sample=true to try the demo dataset.",
        )

    upload_files = [orders, order_items, order_payments, products, customers]
    if category_translation is not None:
        upload_files.append(category_translation)

    try:
        source = _files_to_dict(upload_files)
        payload = run_pipeline(source=source, source_label="Uploaded data")
        return payload
    except MissingTableError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process uploaded data: {e}")


@app.post("/api/report/pdf")
async def report_pdf(
    request: Request,
    orders: Optional[UploadFile] = File(None),
    order_items: Optional[UploadFile] = File(None),
    order_payments: Optional[UploadFile] = File(None),
    products: Optional[UploadFile] = File(None),
    customers: Optional[UploadFile] = File(None),
    category_translation: Optional[UploadFile] = File(None),
    use_sample: bool = False,
):
    """Same inputs as /api/analyze, but streams back the PDF report directly."""
    _enforce_rate_limit(request)

    all_files = (orders, order_items, order_payments, products, customers, category_translation)

    if DEMO_MODE:
        if _any_file_provided(*all_files):
            raise HTTPException(status_code=403, detail=DEMO_UPLOAD_BLOCKED_MESSAGE)
        payload = run_pipeline(source=None, source_label="Sample dataset (demo)")
    elif use_sample:
        payload = run_pipeline(source=None, source_label="Sample dataset (demo)")
    else:
        required = {"orders": orders, "order_items": order_items, "order_payments": order_payments,
                    "products": products, "customers": customers}
        missing = [name for name, f in required.items() if f is None]
        if missing:
            raise HTTPException(status_code=400, detail=f"Missing required file(s): {missing}")
        upload_files = [orders, order_items, order_payments, products, customers]
        if category_translation is not None:
            upload_files.append(category_translation)
        source = _files_to_dict(upload_files)
        payload = run_pipeline(source=source, source_label="Uploaded data")

    try:
        pdf_bytes = build_pdf(payload)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to build PDF: {e}")

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="vaelith-business-health-report.pdf"'},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.api.main:app", host="0.0.0.0", port=8000, reload=True)
