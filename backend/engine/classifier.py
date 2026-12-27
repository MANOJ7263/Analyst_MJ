"""Automatic dataset classification engine for Analyst_MJ.

Classifies datasets using column headers, data types, sample value ranges,
and structural relationships (never relying on column names alone).
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from .utils import normalize_col

DOMAIN_LABELS = {
    "product_sales": "Product & Sales",
    "movie": "Movie & Entertainment",
    "financial": "Financial Analysis",
    "employee": "Employee & HR",
    "customer": "Customer Analytics",
    "marketing": "Marketing Performance",
    "inventory": "Inventory & Stock",
    "ecommerce": "E-Commerce Orders",
    "healthcare": "Healthcare & Clinical",
    "general_numerical": "General Numerical",
    "unknown": "General Dataset",
}

DOMAIN_KEYWORDS: dict[str, dict[str, float]] = {
    "movie": {
        "movie": 3.0, "film": 3.0, "title": 1.6, "box office": 3.2, "collection": 2.6,
        "gross": 2.5, "budget": 2.4, "rating": 2.4, "imdb": 3.2, "genre": 2.8,
        "director": 3.0, "actor": 2.5, "cast": 2.2, "runtime": 2.6, "release": 1.8,
        "review": 2.4, "rotten": 3.0, "ticket": 1.8, "studio": 2.2, "boxoffice": 3.2,
    },
    "product_sales": {
        "product": 3.0, "item": 2.0, "sku": 2.8, "sales": 2.6, "revenue": 2.6,
        "cost": 2.4, "cogs": 3.0, "profit": 2.8, "margin": 2.6, "loss": 2.4,
        "quantity": 2.4, "qty": 2.4, "units": 2.2, "price": 2.0, "discount": 2.2,
        "category": 1.8, "region": 1.8, "order": 1.6, "selling": 2.0, "brand": 1.6,
    },
    "employee": {
        "employee": 3.2, "emp": 2.4, "staff": 2.6, "salary": 3.0, "wage": 2.6,
        "department": 2.8, "dept": 2.4, "hire": 2.6, "tenure": 2.8, "experience": 2.6,
        "role": 2.0, "designation": 2.6, "manager": 2.2, "attrition": 3.2, "bonus": 2.0,
        "performance": 2.0, "payroll": 3.0, "hr": 2.4, "job title": 2.6,
    },
    "financial": {
        "income": 3.0, "expense": 3.0, "net profit": 3.0, "cash flow": 3.2, "balance": 2.4,
        "asset": 2.8, "liability": 3.0, "equity": 2.8, "debit": 3.0, "credit": 3.0,
        "account": 2.2, "transaction": 2.2, "ledger": 3.2, "fiscal": 2.8, "quarter": 2.0,
        "dividend": 3.0, "ebitda": 3.5, "tax": 2.0, "invoice": 2.2, "revenue": 1.8,
    },
    "customer": {
        "customer": 3.2, "client": 2.8, "churn": 3.2, "retention": 3.0, "ltv": 3.2,
        "lifetime": 2.8, "segment": 2.4, "signup": 2.6, "subscription": 2.6, "loyalty": 2.6,
        "membership": 2.4, "repeat": 2.2, "purchase": 2.0, "recency": 3.0, "frequency": 2.2,
        "age": 1.2, "gender": 1.4, "email": 1.6,
    },
    "marketing": {
        "campaign": 3.2, "impression": 3.2, "click": 2.8, "ctr": 3.2, "cpc": 3.2,
        "conversion": 2.8, "ad spend": 3.2, "roas": 3.5, "channel": 2.4, "leads": 2.8,
        "bounce": 2.6, "utm": 3.0, "social": 2.0, "engagement": 2.4, "reach": 2.2,
    },
    "inventory": {
        "stock": 3.0, "inventory": 3.2, "warehouse": 3.0, "reorder": 3.2, "supplier": 2.8,
        "lead time": 3.0, "sku": 2.4, "bin": 2.4, "on hand": 3.0, "safety stock": 3.2,
        "shipment": 2.4, "batch": 2.4, "expiry": 2.6,
    },
    "ecommerce": {
        "order id": 3.0, "cart": 3.0, "checkout": 3.0, "shipping": 2.6, "tracking": 2.6,
        "delivery": 2.4, "payment method": 2.4, "refund": 2.4, "return": 2.0, "marketplace": 2.8,
        "product": 1.5, "customer": 1.5,
    },
    "healthcare": {
        "patient": 3.5, "diagnosis": 3.4, "hospital": 3.0, "doctor": 2.8, "symptom": 3.0,
        "treatment": 2.8, "medicine": 2.8, "dosage": 3.0, "blood": 2.8, "heart": 2.2,
        "bmi": 3.0, "admission": 2.8, "discharge": 2.8, "clinic": 2.8, "disease": 3.0,
    },
}


def classify_dataset(df: pd.DataFrame, profile: dict[str, Any]) -> dict[str, Any]:
    """Return classified domain, confidence (0-100), signals, and ranked candidates."""
    norm_cols = [normalize_col(c) for c in df.columns]
    joined_headers = " | ".join(norm_cols)
    num_cols = profile.get("numeric_columns", [])
    cat_cols = profile.get("categorical_columns", [])
    dt_cols = profile.get("datetime_columns", [])

    scores: dict[str, float] = {k: 0.0 for k in DOMAIN_KEYWORDS}
    reasons: dict[str, list[str]] = {k: [] for k in DOMAIN_KEYWORDS}

    # 1. Column keyword signals
    for domain, kw_map in DOMAIN_KEYWORDS.items():
        for kw, weight in kw_map.items():
            matched_col = next((c for c in df.columns if kw in normalize_col(c)), None)
            if matched_col:
                scores[domain] += weight
                reasons[domain].append(f"column '{matched_col}'")

    # 2. Value & distribution signals (goes beyond header names)
    for col in profile.get("columns", []):
        if col["type"] == "numeric" and col.get("stats"):
            mn, mx = col["stats"].get("min"), col["stats"].get("max")
            norm = normalize_col(col["name"])
            # Rating scale 0-10 or 1-5 boosts movie/product review signals
            if mn is not None and mx is not None and 0 <= mn and mx <= 10:
                if any(k in norm for k in ("rating", "score", "imdb", "stars")):
                    scores["movie"] += 2.2
                    reasons["movie"].append(f"0-10 rating scale in '{col['name']}'")
            # Salary-like distribution boosts employee
            if mn is not None and mx is not None and mn >= 10_000 and mx <= 1_000_000:
                if any(k in norm for k in ("salary", "compensation", "pay", "wage")):
                    scores["employee"] += 2.0
                    reasons["employee"].append(f"compensation range in '{col['name']}'")
        elif col["type"] == "text":
            norm = normalize_col(col["name"])
            if any(k in norm for k in ("review", "comment", "synopsis")):
                scores["movie"] += 1.6
                reasons["movie"].append(f"free-text review column '{col['name']}'")

    # 3. Structural relationship signals
    has_budget = any("budget" in c for c in norm_cols)
    has_gross = any(k in joined_headers for k in ("gross", "box office", "collection", "revenue"))
    if has_budget and has_gross:
        scores["movie"] += 2.8
        reasons["movie"].append("budget + revenue/collection pair")

    has_cost = any(k in joined_headers for k in ("cost", "cogs", "expense"))
    has_rev = any(k in joined_headers for k in ("revenue", "sales", "gross", "selling"))
    if has_cost and has_rev and len(cat_cols) >= 1:
        scores["product_sales"] += 2.2
        reasons["product_sales"].append("revenue + cost + category structure")

    if any(k in joined_headers for k in ("income", "expense")) and dt_cols:
        scores["financial"] += 2.4
        reasons["financial"].append("income/expense time series")

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    best_domain, best_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0.0

    if best_score < 4.0:
        if len(num_cols) >= 2:
            domain = "general_numerical"
            confidence = round(min(72.0, 45.0 + len(num_cols) * 5.0), 1)
            matched_reasons = [f"{len(num_cols)} numerical columns detected"]
        else:
            domain = "unknown"
            confidence = 35.0
            matched_reasons = ["no specialized domain strongly matched; running universal EDA"]
    else:
        domain = best_domain
        margin = max(0.0, best_score - second_score)
        confidence = round(min(98.0, 52.0 + best_score * 3.2 + margin * 2.5), 1)
        matched_reasons = reasons[best_domain][:5]

    candidates = [
        {"domain": d, "label": DOMAIN_LABELS[d], "score": round(s, 1)}
        for d, s in ranked[:4]
        if s > 0
    ]

    return {
        "domain": domain,
        "label": DOMAIN_LABELS[domain],
        "confidence": confidence,
        "reasons": matched_reasons,
        "candidates": candidates,
    }
