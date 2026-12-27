"""Report exporter for Analyst_MJ (CSV, multi-sheet Excel, PDF)."""

from __future__ import annotations

import io
from typing import Any

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def export_csv(df: pd.DataFrame) -> bytes:
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


def export_excel(df: pd.DataFrame, analysis: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
        # Sheet 1: Executive Summary
        kpi_df = pd.DataFrame([
            {"Metric": k["label"], "Value": k["formatted"], "Notes": k.get("subtext", "")}
            for k in analysis["kpis"]
        ])
        kpi_df.to_excel(writer, sheet_name="Summary", index=False, startrow=3)
        ws = writer.sheets["Summary"]
        ws.write(0, 0, "Analyst_MJ — Executive Summary")
        ws.write(1, 0, f"Dataset: {analysis['filename']} | Type: {analysis['classification']['label']} ({analysis['classification']['confidence']}%)")

        # Sheet 2: Insights
        ins_df = pd.DataFrame([
            {"Type": i["kind"].upper(), "Impact": i["impact"].upper(), "Title": i["title"], "Details": i["body"]}
            for i in analysis["insights"]
        ])
        ins_df.to_excel(writer, sheet_name="Insights", index=False)

        # Sheet 3: Data Quality
        prof = analysis["profile"]
        col_df = pd.DataFrame([
            {
                "Column": c["name"],
                "Type": c["type"],
                "Missing": c["missing"],
                "Missing %": c["missing_pct"],
                "Unique": c["unique"],
            }
            for c in prof["columns"]
        ])
        col_df.to_excel(writer, sheet_name="Data Quality", index=False)

        # Sheet 4: Full Data
        df.to_excel(writer, sheet_name="Data", index=False)

    return buf.getvalue()


def export_pdf(analysis: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("MJTitle", parent=styles["Heading1"], fontSize=20, textColor=colors.HexColor("#1e293b"), spaceAfter=4)
    sub_style = ParagraphStyle("MJSub", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#64748b"), spaceAfter=14)
    h2_style = ParagraphStyle("MJH2", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#4f46e5"), spaceBefore=12, spaceAfter=6)
    body_style = ParagraphStyle("MJBody", parent=styles["Normal"], fontSize=9.5, leading=13, textColor=colors.HexColor("#334155"))

    elements: list[Any] = []
    cls = analysis["classification"]
    prof = analysis["profile"]

    elements.append(Paragraph("Analyst_MJ — Analytical Report", title_style))
    elements.append(Paragraph(
        f"File: {analysis['filename']} &nbsp;|&nbsp; Sheet: {analysis['sheet_name']} &nbsp;|&nbsp; "
        f"Detected Type: {cls['label']} ({cls['confidence']}% confidence)",
        sub_style,
    ))

    # 1. Dataset Overview & Quality
    elements.append(Paragraph("1. Dataset Overview & Data Quality", h2_style))
    overview_data = [
        ["Total Rows", f"{prof['row_count']:,}", "Total Columns", str(prof["col_count"])],
        ["Quality Score", f"{prof['quality_score']}%", "Completeness", f"{prof['completeness_pct']}%"],
        ["Missing Cells", str(prof["missing_cells"]), "Duplicate Rows", str(prof["duplicate_rows"])],
        ["Outliers (IQR)", str(prof["outlier_count"]), "Invalid Values", str(prof["invalid_values"])],
    ]
    t = Table(overview_data, colWidths=[1.6 * inch, 1.8 * inch, 1.6 * inch, 1.8 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#475569")),
        ("TEXTCOLOR", (2, 0), (2, -1), colors.HexColor("#475569")),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
        ("FONTNAME", (3, 0), (3, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t)

    # 2. Key KPIs
    elements.append(Paragraph("2. Key Performance Indicators", h2_style))
    kpi_rows = [["Metric", "Value", "Context"]]
    for k in analysis["kpis"]:
        kpi_rows.append([k["label"], k["formatted"], k.get("subtext", "")])
    kt = Table(kpi_rows, colWidths=[2.2 * inch, 1.6 * inch, 3.0 * inch])
    kt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(kt)

    # 3. Insights & Recommendations
    elements.append(Paragraph("3. Key Findings & Recommendations", h2_style))
    for i in analysis["insights"]:
        elements.append(Paragraph(f"<b>[{i['kind'].upper()}] {i['title']}</b>: {i['body']}", body_style))
        elements.append(Spacer(1, 5))

    # 4. Assumptions & Limitations
    if analysis.get("assumptions") or analysis.get("limitations"):
        elements.append(Paragraph("4. Assumptions & Limitations", h2_style))
        for a in analysis.get("assumptions", []):
            elements.append(Paragraph(f"• Assumption: {a}", body_style))
        for lim in analysis.get("limitations", []):
            elements.append(Paragraph(f"• Limitation: {lim}", body_style))

    doc.build(elements)
    return buf.getvalue()
