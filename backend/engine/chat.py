"""Dataset-grounded AI Data Analyst Chat for Analyst_MJ.

Uses an optional LLM API (GEMINI_API_KEY / OPENAI_API_KEY in backend env)
strictly grounded with structured analytics results.
When no API key is configured, answers accurately using deterministic queries
over the actual DataFrame and calculated metrics — never fabricating numbers.
"""

from __future__ import annotations

import json
import os
from typing import Any

import pandas as pd
import requests

from .utils import fmt_number, normalize_col, safe_float


def _call_gemini(question: str, context: str, api_key: str) -> str | None:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
    prompt = (
        "You are Analyst_MJ, a precise AI Data Analyst. "
        "Answer the user's question STRICTLY using the JSON dataset summary below. "
        "Never invent numbers or extrapolate unsupported claims. If data is unavailable, say so clearly. "
        "Keep answers concise, clear, and well-structured.\n\n"
        f"DATASET CONTEXT:\n{context}\n\n"
        f"USER QUESTION: {question}"
    )
    try:
        resp = requests.post(
            url,
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=20,
        )
        if resp.status_code == 200:
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return None
    return None


def _local_answer(
    question: str,
    df: pd.DataFrame,
    analysis: dict[str, Any],
) -> tuple[str, list[str]]:
    q = question.lower().strip()
    profile = analysis["profile"]
    kpis = analysis["kpis"]
    insights = analysis["insights"]
    key_cols = analysis.get("key_columns", {})
    num_cols = profile["numeric_columns"]
    cat_cols = profile["categorical_columns"]
    suggestions = [
        "Generate a management summary",
        "What are the major problems in this dataset?",
        "What insights can you identify?",
    ]

    # Management summary / overview
    if any(k in q for k in ("summary", "overview", "management", "tell me about", "explain")):
        kpi_lines = [f"- **{k['label']}**: {k['formatted']}" + (f" ({k['subtext']})" if k.get("subtext") else "") for k in kpis[:6]]
        ins_lines = [f"- **{i['title']}**: {i['body']}" for i in insights[:4]]
        ans = (
            f"### Management Summary ({analysis['classification']['label']})\n"
            f"Analyzed **{profile['row_count']:,} records** across **{profile['col_count']} columns** "
            f"(Data Quality: **{profile['quality_score']}%**).\n\n"
            f"**Key Metrics**\n" + "\n".join(kpi_lines) + "\n\n"
            f"**Top Findings**\n" + "\n".join(ins_lines)
        )
        return ans, suggestions

    # Problems / data quality / errors / missing / loss
    if any(k in q for k in ("problem", "issue", "quality", "missing", "duplicate", "outlier", "error", "risk")):
        lines = [
            f"- **Completeness**: {profile['completeness_pct']}% ({profile['missing_cells']} missing cells)",
            f"- **Duplicate rows**: {profile['duplicate_rows']}",
            f"- **Invalid numeric values**: {profile['invalid_values']}",
            f"- **Statistical outliers (IQR)**: {profile['outlier_count']}",
        ]
        risk_insights = [i for i in insights if i["kind"] in {"negative", "warning"}]
        if risk_insights:
            lines.append("\n**Flagged Risks & Warnings**")
            for r in risk_insights[:5]:
                lines.append(f"- **{r['title']}**: {r['body']}")
        return "### Data Quality & Risk Report\n" + "\n".join(lines), suggestions

    # Profit / loss / margin / roi
    if any(k in q for k in ("profit", "loss", "margin", "roi")):
        matched = [k for k in kpis if any(w in k["label"].lower() for w in ("profit", "loss", "margin", "roi", "hit rate"))]
        if matched:
            lines = [f"- **{k['label']}**: {k['formatted']}" + (f" — {k['subtext']}" if k.get("subtext") else "") for k in matched]
            loss_ins = [i for i in insights if "loss" in i["title"].lower() or "profit" in i["title"].lower() or "roi" in i["title"].lower()]
            if loss_ins:
                lines.append("\n**Details**")
                for i in loss_ins[:4]:
                    lines.append(f"- **{i['title']}**: {i['body']}")
            return "\n".join(lines), suggestions
        return (
            "Profit/Loss could not be calculated because this dataset does not contain both a revenue/collection column "
            "and a cost/budget column (or an explicit profit column). "
            f"Available numeric columns are: {', '.join(num_cols) if num_cols else 'none'}.",
            suggestions,
        )

    # Top / highest / best / compare top 5
    if any(k in q for k in ("top", "highest", "best", "compare", "largest", "leading")):
        target_num = None
        for c in num_cols:
            if normalize_col(c) in q or any(tok in q for tok in normalize_col(c).split() if len(tok) > 2):
                target_num = c
                break
        if not target_num:
            target_num = key_cols.get("revenue") or key_cols.get("profit") or (num_cols[0] if num_cols else None)
        target_cat = key_cols.get("product") or key_cols.get("title") or key_cols.get("region") or (cat_cols[0] if cat_cols else None)
        if target_cat and target_num:
            n = 5 if "5" in q or "five" in q else 5
            grp = df.groupby(target_cat, as_index=False)[target_num].sum().sort_values(target_num, ascending=False).head(n)
            lines = [f"{i+1}. **{row[target_cat]}**: {fmt_number(float(row[target_num]))}" for i, (_, row) in enumerate(grp.iterrows())]
            return f"### Top {len(grp)} by {target_num}\n" + "\n".join(lines), suggestions

    # Worst / lowest / poorly
    if any(k in q for k in ("worst", "lowest", "poor", "weak", "bottom", "least")):
        target_num = key_cols.get("revenue") or (num_cols[0] if num_cols else None)
        target_cat = (
            key_cols.get("region") if "region" in q or "country" in q
            else key_cols.get("product") or key_cols.get("title") or (cat_cols[0] if cat_cols else None)
        )
        if target_cat and target_num:
            grp = df.groupby(target_cat, as_index=False)[target_num].sum().sort_values(target_num, ascending=True).head(5)
            lines = [f"{i+1}. **{row[target_cat]}**: {fmt_number(float(row[target_num]))}" for i, (_, row) in enumerate(grp.iterrows())]
            return f"### Lowest Performing {target_cat} by {target_num}\n" + "\n".join(lines), suggestions

    # Trend / monthly / yearly
    if any(k in q for k in ("trend", "month", "year", "time", "growth")):
        trend_charts = [c for c in analysis["charts"] if c["type"] in {"line", "area"}]
        if trend_charts:
            tc = trend_charts[0]
            s = tc["series"][0]
            lines = [f"- **{lbl}**: {fmt_number(val)}" for lbl, val in zip(tc["labels"], s["data"])]
            return f"### {tc['title']}\n" + "\n".join(lines[:14]), suggestions
        return "No date/time column was detected in this dataset, so a time-series trend cannot be calculated.", suggestions

    # Specific numeric column total/average inquiry
    for c in num_cols:
        norm = normalize_col(c)
        if norm in q or any(tok in q for tok in norm.split() if len(tok) > 3):
            total_v = safe_float(df[c].sum())
            mean_v = safe_float(df[c].mean())
            mn_v = safe_float(df[c].min())
            mx_v = safe_float(df[c].max())
            return (
                f"### Stats for **{c}**\n"
                f"- **Total**: {fmt_number(total_v)}\n"
                f"- **Average**: {fmt_number(mean_v)}\n"
                f"- **Min**: {fmt_number(mn_v)}\n"
                f"- **Max**: {fmt_number(mx_v)}",
                suggestions,
            )

    # Default insights answer
    ins_lines = [f"- **{i['title']}**: {i['body']}" for i in insights[:6]]
    return "### Key Insights Found\n" + "\n".join(ins_lines), suggestions


def answer_question(
    question: str,
    df: pd.DataFrame,
    analysis: dict[str, Any],
) -> dict[str, Any]:
    """Answer user question using optional LLM API or deterministic local query engine."""
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        context_obj = {
            "classification": analysis["classification"],
            "profile_summary": {
                "rows": analysis["profile"]["row_count"],
                "columns": analysis["profile"]["col_count"],
                "quality_score": analysis["profile"]["quality_score"],
                "missing_cells": analysis["profile"]["missing_cells"],
                "duplicate_rows": analysis["profile"]["duplicate_rows"],
            },
            "kpis": analysis["kpis"],
            "insights": analysis["insights"],
            "assumptions": analysis["assumptions"],
            "limitations": analysis["limitations"],
        }
        llm_reply = _call_gemini(question, json.dumps(context_obj, default=str), gemini_key)
        if llm_reply:
            return {"answer": llm_reply, "engine": "gemini", "suggestions": ["Show data quality risks", "Compare the top 5 performers"]}

    answer, suggestions = _local_answer(question, df, analysis)
    return {"answer": answer, "engine": "local_analytics", "suggestions": suggestions}
