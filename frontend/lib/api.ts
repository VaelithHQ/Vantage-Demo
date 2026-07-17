import { AnalysisPayload, UploadKey } from "./types";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

function buildFormData(files: Partial<Record<UploadKey, File>>): FormData {
  const formData = new FormData();
  (Object.keys(files) as UploadKey[]).forEach((key) => {
    const file = files[key];
    if (file) formData.append(key, file);
  });
  return formData;
}

async function parseErrorDetail(res: Response): Promise<string> {
  try {
    const body = await res.json();
    return body?.detail || res.statusText;
  } catch {
    return res.statusText;
  }
}

/**
 * Wraps fetch so a connection-level failure (backend not running, wrong
 * port, CORS block) produces a message that actually tells the person what
 * to check, instead of the browser's bare "Failed to fetch" — which is the
 * same generic text for "server is down" as it is for "no internet."
 */
async function safeFetch(url: string, init?: RequestInit): Promise<Response> {
  try {
    return await fetch(url, init);
  } catch {
    throw new Error(
      `Can't reach the backend at ${API_BASE_URL}. Make sure it's running ` +
        `(uvicorn src.api.main:app --reload --port 8000, in a separate terminal), ` +
        `and that NEXT_PUBLIC_API_URL in frontend/.env.local points at it.`
    );
  }
}

export async function analyzeUploadedFiles(
  files: Partial<Record<UploadKey, File>>
): Promise<AnalysisPayload> {
  const formData = buildFormData(files);
  const res = await safeFetch(`${API_BASE_URL}/api/analyze`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function analyzeSampleData(): Promise<AnalysisPayload> {
  const res = await safeFetch(`${API_BASE_URL}/api/analyze?use_sample=true`, {
    method: "POST",
    body: new FormData(), // empty but explicit multipart body — avoids relying on
    // server-side edge-case handling of a body-less POST alongside File() params
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

/**
 * Streams back the PDF and either downloads it to disk or opens it in a
 * new tab for viewing. `openInTab: true` is meant for public/demo builds —
 * embedding a demo that force-downloads a file to a stranger's Downloads
 * folder is unnecessarily heavy-handed when they can just view it.
 *
 * The tab is opened synchronously, before any `await`, and only navigated
 * to the real blob URL once it's ready. Calling window.open() *after* an
 * awaited fetch is a common mistake — several browsers (Safari especially)
 * no longer consider that a direct result of the click by then, and silently
 * block it as a popup. Opening blank first and filling it in later sidesteps
 * that entirely.
 */
export async function downloadPdfReport(
  files: Partial<Record<UploadKey, File>> | null,
  useSample: boolean,
  openInTab: boolean = false
): Promise<void> {
  const previewWindow = openInTab ? window.open("", "_blank") : null;
  if (openInTab && previewWindow) {
    previewWindow.document.write("Loading report…");
  }

  const url = `${API_BASE_URL}/api/report/pdf${useSample ? "?use_sample=true" : ""}`;
  let res: Response;
  try {
    res = await safeFetch(url, {
      method: "POST",
      body: useSample || !files ? new FormData() : buildFormData(files),
    });
  } catch (e) {
    previewWindow?.close();
    throw e;
  }
  if (!res.ok) {
    previewWindow?.close();
    throw new Error(await parseErrorDetail(res));
  }
  const blob = await res.blob();
  const objectUrl = window.URL.createObjectURL(blob);

  if (openInTab) {
    if (previewWindow) {
      previewWindow.location.href = objectUrl;
    } else {
      // Popup was blocked despite our best effort — fall back to same-tab navigation.
      window.open(objectUrl, "_blank");
    }
    setTimeout(() => window.URL.revokeObjectURL(objectUrl), 60_000);
    return;
  }

  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = "vaelith-business-health-report.pdf";
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(objectUrl);
}
