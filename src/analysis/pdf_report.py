"""
PDF Export — builds the client-facing report matching spec section 5.2:
Cover -> Executive Summary -> Revenue Trends -> KPIs -> Product Performance
-> Customer Segments -> Recommendations -> Footer.

Uses reportlab directly (pure Python, no system-level deps like wkhtmltopdf
or a headless browser) so this runs anywhere the rest of the backend does.

Visual language is deliberately identical to the website: pure black/grey
monochrome (no hue anywhere), sampled from the Vaelith logo's own metallic
gradient. Cover page is a centered logo + wordmark composition; content
pages stay plain and printable.
"""
import io
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

# Monochrome palette — matches frontend/tailwind.config.js exactly, both
# sampled from the same source (the logo's black-to-white gradient).
INK = colors.HexColor("#141414")
INK_SOFT = colors.HexColor("#3A3A3A")
LINE = colors.HexColor("#D9D9D9")
SLATE = colors.HexColor("#767676")
PAPER = colors.HexColor("#F5F5F4")
WHITE = colors.white

# Content pages stay light/printable — a fully black PDF is awkward to print
# or read in most viewers. The cover page instead goes fully dark to match
# the website, since a cover is a branding moment, not a working document.
COVER_BG = colors.HexColor("#131313")
COVER_INK = colors.HexColor("#F2F2F0")
COVER_SLATE = colors.HexColor("#9A9A98")
COVER_LINE = colors.HexColor("#3A3A3A")

LOGO_PATH = Path(__file__).resolve().parents[2] / "src" / "assets" / "vaelith-logo.png"


def _styles():
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle("VaelithTitle", parent=ss["Title"], textColor=INK,
                           fontName="Helvetica-Bold", fontSize=26, leading=30))
    ss.add(ParagraphStyle("VaelithH2", parent=ss["Heading2"], textColor=INK,
                           fontName="Helvetica-Bold", fontSize=14, spaceBefore=18, spaceAfter=8))
    ss.add(ParagraphStyle("VaelithBody", parent=ss["BodyText"], textColor=INK_SOFT,
                           fontName="Helvetica", fontSize=10, leading=15, alignment=TA_LEFT))
    ss.add(ParagraphStyle("VaelithCaption", parent=ss["BodyText"], textColor=SLATE,
                           fontName="Helvetica-Oblique", fontSize=8.5, leading=12))
    ss.add(ParagraphStyle("VaelithTag", parent=ss["BodyText"], textColor=SLATE,
                           fontName="Helvetica", fontSize=9, leading=12))
    ss.add(ParagraphStyle("VaelithTagRight", parent=ss["BodyText"], textColor=SLATE,
                           fontName="Helvetica", fontSize=8, leading=11, alignment=TA_RIGHT))
    # Cover-page variants — same type scale, light text for the dark cover
    # background, centered composition (logo + wordmark + title, no metadata strip).
    ss.add(ParagraphStyle("CoverTitle", parent=ss["Title"], textColor=COVER_INK,
                           fontName="Helvetica-Bold", fontSize=26, leading=30, alignment=TA_CENTER))
    ss.add(ParagraphStyle("CoverBody", parent=ss["BodyText"], textColor=COVER_SLATE,
                           fontName="Helvetica", fontSize=10, leading=15, alignment=TA_CENTER))
    ss.add(ParagraphStyle("CoverTag", parent=ss["BodyText"], textColor=COVER_SLATE,
                           fontName="Helvetica", fontSize=9, leading=14, alignment=TA_CENTER))
    ss.add(ParagraphStyle("CoverBrand", parent=ss["BodyText"], textColor=COVER_SLATE,
                           fontName="Helvetica-Bold", fontSize=13, spaceAfter=6, alignment=TA_CENTER))
    return ss


def _table(data, col_widths, header_bg=INK, align_right_from=1):
    t = Table(data, colWidths=col_widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        ("TOPPADDING", (0, 0), (-1, 0), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, LINE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PAPER]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    for col in range(align_right_from, len(data[0])):
        style.append(("ALIGN", (col, 0), (col, -1), "RIGHT"))
    t.setStyle(TableStyle(style))
    return t


def _cover_page(canvas, doc):
    """Fills the cover page with the dark background, then draws a matching footer on top."""
    canvas.saveState()
    canvas.setFillColor(COVER_BG)
    canvas.rect(0, 0, letter[0], letter[1], fill=1, stroke=0)
    canvas.setStrokeColor(COVER_LINE)
    canvas.setLineWidth(0.5)
    canvas.line(0.75 * inch, 0.65 * inch, letter[0] - 0.75 * inch, 0.65 * inch)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(COVER_SLATE)
    canvas.drawString(0.75 * inch, 0.45 * inch, "Generated by Vaelith · Engineering Clarity from Complexity.")
    canvas.drawRightString(letter[0] - 0.75 * inch, 0.45 * inch, f"Page {doc.page}")
    canvas.restoreState()


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(0.75 * inch, 0.65 * inch, letter[0] - 0.75 * inch, 0.65 * inch)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SLATE)
    canvas.drawString(0.75 * inch, 0.45 * inch, "Generated by Vaelith · Engineering Clarity from Complexity.")
    canvas.drawRightString(letter[0] - 0.75 * inch, 0.45 * inch, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf(payload: dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=letter,
        topMargin=0.9 * inch, bottomMargin=0.9 * inch,
        leftMargin=0.75 * inch, rightMargin=0.75 * inch,
        title="Vaelith Business Health Report",
    )
    ss = _styles()
    story = []

    meta = payload["meta"]
    kpis = payload["kpis"]
    trend = payload["revenue_trend"]
    products = payload["product_performance"]
    segments = payload["customer_segments"]

    # ---- Cover ----
    story.append(Spacer(1, 2.4 * inch))

    if LOGO_PATH.exists():
        logo_w = 0.62 * inch
        logo = Image(str(LOGO_PATH), width=logo_w, height=logo_w * (149 / 163))
        logo.hAlign = "CENTER"
        story.append(logo)
        story.append(Spacer(1, 0.22 * inch))

    story.append(Paragraph("VAELITH", ss["CoverBrand"]))
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph("Business Health Report", ss["CoverTitle"]))
    story.append(Spacer(1, 0.22 * inch))
    story.append(Paragraph(
        f"Period covered: {meta.get('period_start')} &mdash; {meta.get('period_end')}", ss["CoverTag"]
    ))
    story.append(Paragraph(f"Data source: {meta.get('source_label')}", ss["CoverTag"]))
    story.append(Paragraph(
        f"Generated {datetime.fromisoformat(meta['generated_at']).strftime('%B %d, %Y')}", ss["CoverTag"]
    ))
    story.append(Spacer(1, 0.35 * inch))
    story.append(Paragraph(
        f"{meta.get('total_orders_analyzed', 0):,} delivered orders analyzed across "
        f"{meta.get('total_customers_analyzed', 0):,} customers.", ss["CoverBody"]
    ))
    story.append(PageBreak())

    # ---- Executive Summary ----
    story.append(Paragraph("Executive Summary", ss["VaelithH2"]))
    story.append(Paragraph(payload["executive_summary"], ss["VaelithBody"]))

    # ---- Revenue Trends ----
    story.append(Paragraph("Revenue Trends", ss["VaelithH2"]))
    monthly = trend["monthly"][-12:]  # last 12 months keeps the table readable
    rows = [["Month", "Revenue", "Orders", "Growth"]]
    for m in monthly:
        growth = f"{m['growth_rate'] * 100:+.1f}%" if m["growth_rate"] is not None else "—"
        label = m["period"] + (" *" if m.get("is_partial") else "")
        rows.append([label, f"R$ {m['revenue']:,.2f}", str(m["orders"]), growth])
    story.append(_table(rows, [1.6 * inch, 1.8 * inch, 1.1 * inch, 1.1 * inch]))
    if trend["summary"].get("latest_period_is_partial"):
        story.append(Spacer(1, 4))
        story.append(Paragraph(
            "* Most recent month is still in progress; excluded from the growth-rate calculation above.",
            ss["VaelithCaption"],
        ))

    # ---- KPIs ----
    story.append(Paragraph("Key Performance Indicators", ss["VaelithH2"]))
    kpi_rows = [
        ["Metric", "Value"],
        ["Average Order Value", f"R$ {kpis['average_order_value']:,.2f}"],
        ["Total Customers", f"{kpis['total_customers']:,}"],
        ["Repeat Purchase Rate", f"{kpis['repeat_purchase_rate'] * 100:.1f}%"],
        ["Top Category", (kpis.get("top_category") or "—").replace("_", " ").title()],
        ["Total Revenue (period)", f"R$ {kpis['total_revenue']:,.2f}"],
        ["Total Orders", f"{kpis['total_orders']:,}"],
    ]
    story.append(_table(kpi_rows, [3 * inch, 2.6 * inch], align_right_from=1))

    story.append(PageBreak())

    # ---- Product Performance ----
    story.append(Paragraph("Product Performance", ss["VaelithH2"]))
    story.append(Paragraph("Top 10 products by revenue", ss["VaelithTag"]))
    top_rows = [["Product ID", "Category", "Revenue", "Units"]]
    for p in products["top_products"]:
        top_rows.append([p["product_id"][:16] + "…", p["category"].replace("_", " ").title(),
                          f"R$ {p['revenue']:,.2f}", str(p["units_sold"])])
    story.append(_table(top_rows, [1.5 * inch, 1.9 * inch, 1.4 * inch, 0.8 * inch]))

    story.append(Spacer(1, 10))
    story.append(Paragraph("Bottom 5 products by revenue", ss["VaelithTag"]))
    bottom_rows = [["Product ID", "Category", "Revenue", "Units"]]
    for p in products["bottom_products"]:
        bottom_rows.append([p["product_id"][:16] + "…", p["category"].replace("_", " ").title(),
                             f"R$ {p['revenue']:,.2f}", str(p["units_sold"])])
    story.append(_table(bottom_rows, [1.5 * inch, 1.9 * inch, 1.4 * inch, 0.8 * inch]))

    # ---- Customer Segments ----
    story.append(Paragraph("Customer Segments (RFM)", ss["VaelithH2"]))
    story.append(Paragraph(
        "Rule-based recency / frequency / monetary scoring — not a trained model.", ss["VaelithCaption"]
    ))
    seg_rows = [["Segment", "Customers", "Share", "Total Spend"]]
    for s in segments:
        seg_rows.append([s["segment"], f"{s['customers']:,}", f"{s['share'] * 100:.1f}%",
                          f"R$ {s['total_monetary']:,.2f}"])
    story.append(_table(seg_rows, [1.8 * inch, 1.2 * inch, 1 * inch, 1.6 * inch]))

    story.append(PageBreak())

    # ---- Recommendations ----
    story.append(Paragraph("Recommendations", ss["VaelithH2"]))
    for i, rec in enumerate(payload["recommendations"], start=1):
        story.append(Paragraph(f"{i}. {rec}", ss["VaelithBody"]))
        story.append(Spacer(1, 4))

    doc.build(story, onFirstPage=_cover_page, onLaterPages=_footer)
    return buf.getvalue()
