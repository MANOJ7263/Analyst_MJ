"""FastAPI Backend Server for Analyst_MJ."""

from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Any

import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

from engine.analytics import run_analytics
from engine.chat import answer_question
from engine.classifier import DOMAIN_LABELS, classify_dataset
from engine.exporter import export_csv, export_excel, export_pdf
from engine.profiler import build_processed_and_profile, read_spreadsheet
from engine.samples import get_sample_csv
from engine.storage import delete_history, init_db, list_history, save_history
from engine.utils import sanitize_for_json

load_dotenv()

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "25"))
ALLOWED_EXTS = {"xlsx", "xls", "csv", "tsv"}
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]

app = FastAPI(title="Analyst_MJ API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS if "*" not in CORS_ORIGINS else ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session cache (holds raw bytes + processed DataFrame + analysis)
_SESSIONS: dict[str, dict[str, Any]] = {}


class ChatRequest(BaseModel):
    analysis_id: str
    question: str


class PasteRequest(BaseModel):
    text: str
    filename: str = "Pasted_Dataset.csv"


def _process_dataset(
    content: bytes,
    filename: str,
    sheet_name: str | None = None,
    domain_override: str | None = None,
    existing_id: str | None = None,
) -> dict[str, Any]:
    raw_df, sheets, chosen_sheet = read_spreadsheet(content, filename, sheet_name=sheet_name)
    if raw_df.empty:
        raise ValueError("The uploaded sheet contains no data rows.")

    processed_df, profile = build_processed_and_profile(raw_df)
    classification = classify_dataset(processed_df, profile)
    active_domain = domain_override if (domain_override and domain_override in DOMAIN_LABELS) else classification["domain"]
    analytics_result = run_analytics(processed_df, profile, active_domain)

    # Preview table rows (cap to 500 for snappy browser rendering; full df stays in backend)
    preview_df = raw_df.dropna(how="all").reset_index(drop=True).copy()
    for col_name, values in analytics_result.get("extra_columns", {}).items():
        if len(values) == len(preview_df):
            preview_df[col_name] = values

    table_columns = [str(c) for c in preview_df.columns]
    table_rows = sanitize_for_json(preview_df.head(500).to_dict(orient="records"))

    analysis_id = existing_id or str(uuid.uuid4())
    payload = sanitize_for_json({
        "id": analysis_id,
        "filename": filename,
        "sheets": sheets,
        "sheet_name": chosen_sheet,
        "classification": {
            **classification,
            "active_domain": active_domain,
            "active_label": DOMAIN_LABELS.get(active_domain, classification["label"]),
        },
        "profile": profile,
        "kpis": analytics_result["kpis"],
        "insights": analytics_result["insights"],
        "charts": analytics_result["charts"],
        "geo": analytics_result["geo"],
        "assumptions": analytics_result["assumptions"],
        "limitations": analytics_result["limitations"],
        "key_columns": analytics_result["key_columns"],
        "table": {
            "columns": table_columns,
            "rows": table_rows,
            "total_rows": int(len(preview_df)),
            "truncated": len(preview_df) > 500,
        },
    })

    _SESSIONS[analysis_id] = {
        "raw_bytes": content,
        "filename": filename,
        "sheet_name": chosen_sheet,
        "processed_df": processed_df,
        "preview_df": preview_df,
        "analysis": payload,
    }
    save_history(
        analysis_id=analysis_id,
        filename=filename,
        sheet_name=chosen_sheet,
        domain=DOMAIN_LABELS.get(active_domain, classification["label"]),
        confidence=float(classification["confidence"]),
        row_count=profile["row_count"],
        col_count=profile["col_count"],
        kpis=payload["kpis"],
    )
    return payload


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "app": "Analyst_MJ",
        "llm_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "max_upload_mb": MAX_UPLOAD_MB,
    }


@app.post("/api/upload")
async def upload_file(
    file: UploadFile = File(...),
    sheet_name: str | None = Query(default=None),
) -> dict[str, Any]:
    filename = Path(file.filename or "dataset.csv").name
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext not in ALLOWED_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '.{ext}'. Please upload an Excel (.xlsx, .xls) or CSV (.csv) file.",
        )
    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds the {MAX_UPLOAD_MB} MB limit.")
    try:
        return _process_dataset(content, filename, sheet_name=sheet_name)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not analyze file: {exc}") from exc


@app.post("/api/paste")
def paste_data(req: PasteRequest) -> dict[str, Any]:
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Clipboard text is empty.")
    ext = "tsv" if "\t" in text.splitlines()[0] else "csv"
    name = req.filename if req.filename.lower().endswith((".csv", ".tsv")) else f"Pasted_Dataset.{ext}"
    try:
        return _process_dataset(text.encode("utf-8"), name)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse pasted data: {exc}") from exc


@app.get("/api/sample/{kind}")
def load_sample(kind: str) -> dict[str, Any]:
    content, filename = get_sample_csv(kind)
    return _process_dataset(content, filename)


@app.get("/api/analysis/{analysis_id}")
def get_analysis(
    analysis_id: str,
    sheet_name: str | None = Query(default=None),
    domain: str | None = Query(default=None),
) -> dict[str, Any]:
    session = _SESSIONS.get(analysis_id)
    if not session:
        raise HTTPException(status_code=404, detail="Analysis session expired. Please re-upload the file.")
    if sheet_name or domain:
        return _process_dataset(
            session["raw_bytes"],
            session["filename"],
            sheet_name=sheet_name or session["sheet_name"],
            domain_override=domain,
            existing_id=analysis_id,
        )
    return session["analysis"]


@app.get("/api/history")
def get_history() -> list[dict[str, Any]]:
    return list_history()


@app.delete("/api/history/{analysis_id}")
def remove_history(analysis_id: str) -> dict[str, str]:
    _SESSIONS.pop(analysis_id, None)
    delete_history(analysis_id)
    return {"status": "deleted"}


@app.post("/api/chat")
def chat(req: ChatRequest) -> dict[str, Any]:
    session = _SESSIONS.get(req.analysis_id)
    if not session:
        raise HTTPException(status_code=404, detail="Analysis session not found. Please upload a file first.")
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    return answer_question(question, session["processed_df"], session["analysis"])


@app.get("/api/export/{analysis_id}/{fmt}")
def export_report(analysis_id: str, fmt: str) -> Response:
    session = _SESSIONS.get(analysis_id)
    if not session:
        raise HTTPException(status_code=404, detail="Analysis session not found.")
    stem = Path(session["filename"]).stem.replace(" ", "_")
    fmt = fmt.lower().strip()
    if fmt == "csv":
        data = export_csv(session["preview_df"])
        return Response(
            content=data,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{stem}_AnalystMJ.csv"'},
        )
    if fmt in {"xlsx", "excel"}:
        data = export_excel(session["preview_df"], session["analysis"])
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{stem}_AnalystMJ_Report.xlsx"'},
        )
    if fmt == "pdf":
        data = export_pdf(session["analysis"])
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{stem}_AnalystMJ_Report.pdf"'},
        )
    raise HTTPException(status_code=400, detail="Unsupported export format. Use csv, excel, or pdf.")
