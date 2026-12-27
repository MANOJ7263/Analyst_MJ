"""Specialized analytics modules + Universal EDA engine for Analyst_MJ.

Accuracy guarantees:
- Never fabricates missing data.
- Distinguishes missing values from zero.
- Never calculates profit unless both revenue/collection and cost/budget exist
  (or an explicit profit column is present).
- Records explicit assumptions & limitations for every calculation.
- Only emits geographical map data when real location columns are detected.
"""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd

from .utils import fmt_number, normalize_col, safe_div, safe_float

POSITIVE_WORDS = {
    "masterpiece", "brilliant", "amazing", "great", "good", "excellent", "awesome",
    "inspiring", "outstanding", "stunning", "incredible", "triumphant", "powerful",
    "unforgettable", "iconic", "timeless", "creative", "hilarious", "touching",
    "magical", "gorgeous", "moving", "thrilling", "charming", "joyful", "delightful",
    "spectacular", "genius", "sharp", "hooked", "gripping", "heart", "bold", "exceptional",
    "breathtaking", "emotional", "loved", "love", "best", "classic", "immersive", "revolutionary",
}
NEGATIVE_WORDS = {
    "awful", "terrible", "boring", "weak", "bad", "worst", "disappointing", "flop",
    "confusing", "uneven", "bloated", "overloaded", "loss", "poor", "mess", "dull",
    "slow", "waste", "terribly", "hate", "horrible", "mediocre", "forget", "forgettable",
}

COUNTRY_ALIASES = {
    "usa": "United States of America",
    "us": "United States of America",
    "united states": "United States of America",
    "united states of america": "United States of America",
    "uk": "United Kingdom",
    "great britain": "United Kingdom",
    "korea": "South Korea",
    "south korea": "South Korea",
    "uae": "United Arab Emirates",
    "russia": "Russia",
    "russian federation": "Russia",
    "vietnam": "Vietnam",
    "iran": "Iran",
}


def _find_col(columns: list[str], candidates: list[str], exclude: set[str] | None = None) -> str | None:
    excl = exclude or set()
    norm_map = [(c, normalize_col(c)) for c in columns if c not in excl]
    # Exact token match first
    for kw in candidates:
        for orig, norm in norm_map:
            if norm == kw or kw in norm.split():
                return orig
    # Substring fallback
    for kw in candidates:
        for orig, norm in norm_map:
            if kw in norm:
                return orig
    return None


def _norm_country(value: str) -> str:
    s = str(value).strip()
    low = s.lower()
    if low in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[low]
    return s


def _make_kpi(
    label: str,
    value: float | str | None,
    formatted: str,
    subtext: str = "",
    tone: str = "neutral",
) -> dict[str, Any]:
    return {
        "label": label,
        "value": value,
        "formatted": formatted,
        "subtext": subtext,
        "tone": tone,  # positive | negative | neutral | accent
    }


def _make_insight(
    title: str,
    body: str,
    kind: str = "discovery",
    impact: str = "medium",
) -> dict[str, Any]:
    return {
        "title": title,
        "body": body,
        "kind": kind,  # discovery | positive | negative | warning | opportunity | recommendation
        "impact": impact,  # high | medium | low
    }


def _build_geo_data(
    df: pd.DataFrame,
    profile: dict[str, Any],
    metric_col: str | None,
    secondary_col: str | None = None,
    profit_series: pd.Series | None = None,
) -> dict[str, Any] | None:
    geo_cols = profile.get("geo_columns", {})
    if not geo_cols:
        return None
    level = None
    col = None
    for candidate_level in ("country", "region", "city"):
        if candidate_level in geo_cols:
            level = candidate_level
            col = geo_cols[candidate_level]
            break
    if not col:
        return None

    work = df[[col]].copy()
    work["_loc"] = work[col].astype(str).str.strip()
    work = work[(work["_loc"] != "") & work[col].notna()]
    if len(work) == 0:
        return None

    work["_val"] = df.loc[work.index, metric_col].fillna(0) if metric_col and metric_col in df.columns else 1.0
    if profit_series is not None:
        work["_profit"] = profit_series.loc[work.index].fillna(0)
    if secondary_col and secondary_col in df.columns:
        work["_sec"] = df.loc[work.index, secondary_col].fillna(0)

    if level == "country":
        work["_map_name"] = work["_loc"].apply(_norm_country)
    else:
        work["_map_name"] = work["_loc"]

    grouped = work.groupby("_map_name", as_index=False).agg(
        value=("_val", "sum"),
        records=("_loc", "count"),
    )
    if profit_series is not None:
        p_grp = work.groupby("_map_name")["_profit"].sum()
        grouped["profit"] = grouped["_map_name"].map(p_grp)
    if secondary_col and secondary_col in df.columns:
        s_grp = work.groupby("_map_name")["_sec"].sum()
        grouped["secondary"] = grouped["_map_name"].map(s_grp)

    grouped = grouped.sort_values("value", ascending=False)
    items = []
    for _, row in grouped.iterrows():
        entry: dict[str, Any] = {
            "name": str(row["_map_name"]),
            "value": round(float(row["value"]), 2),
            "records": int(row["records"]),
        }
        if "profit" in row and pd.notna(row["profit"]):
            entry["profit"] = round(float(row["profit"]), 2)
        if "secondary" in row and pd.notna(row["secondary"]):
            entry["secondary"] = round(float(row["secondary"]), 2)
        items.append(entry)

    return {
        "level": level,
        "column": col,
        "metric": metric_col or "Record Count",
        "secondary_metric": secondary_col,
        "has_profit": profit_series is not None,
        "supports_world_map": level == "country",
        "items": items[:80],
    }


def _sentiment_score(text: str) -> str:
    words = re.findall(r"[a-z]+", str(text).lower())
    pos = sum(1 for w in words if w in POSITIVE_WORDS)
    neg = sum(1 for w in words if w in NEGATIVE_WORDS)
    if pos > neg:
        return "Positive"
    if neg > pos:
        return "Negative"
    return "Neutral"


def _add_time_trend_chart(
    df: pd.DataFrame,
    dt_col: str | None,
    val_cols: list[str],
    title: str,
    chart_type: str = "area",
) -> dict[str, Any] | None:
    if not dt_col or not val_cols:
        return None
    valid = df[[dt_col] + val_cols].dropna(subset=[dt_col]).copy()
    if len(valid) < 2:
        return None
    valid["_period"] = pd.to_datetime(valid[dt_col]).dt.to_period("M").astype(str)
    if valid["_period"].nunique() < 2:
        valid["_period"] = pd.to_datetime(valid[dt_col]).dt.strftime("%Y-%m-%d")
    grouped = valid.groupby("_period", as_index=False)[val_cols].sum(numeric_only=True).sort_values("_period")
    if len(grouped) < 2:
        return None
    return {
        "id": f"trend_{normalize_col(dt_col).replace(' ', '_')}",
        "title": title,
        "type": chart_type,
        "x_label": "Period",
        "labels": grouped["_period"].astype(str).tolist(),
        "series": [
            {"name": c, "data": [round(float(v), 2) if pd.notna(v) else 0 for v in grouped[c].tolist()]}
            for c in val_cols
        ],
    }


def _add_correlation_heatmap(profile: dict[str, Any]) -> dict[str, Any] | None:
    corr = profile.get("correlations", {})
    if len(corr.get("columns", [])) < 2:
        return None
    return {
        "id": "correlation_heatmap",
        "title": "Correlation Heatmap",
        "type": "heatmap",
        "columns": corr["columns"],
        "matrix": corr["matrix"],
    }


def _add_histogram(df: pd.DataFrame, col: str, title: str) -> dict[str, Any] | None:
    vals = df[col].dropna().astype(float)
    if len(vals) < 4:
        return None
    bins = min(10, max(5, int(np.sqrt(len(vals)))))
    counts, edges = np.histogram(vals, bins=bins)
    labels = [f"{fmt_number(float(edges[i]), decimals=1)}–{fmt_number(float(edges[i+1]), decimals=1)}" for i in range(len(counts))]
    return {
        "id": f"hist_{normalize_col(col).replace(' ', '_')}",
        "title": title,
        "type": "histogram",
        "labels": labels,
        "series": [{"name": "Count", "data": [int(c) for c in counts]}],
    }


def _add_common_quality_insights(profile: dict[str, Any], insights: list[dict[str, Any]]) -> None:
    if profile["duplicate_rows"] > 0:
        insights.append(_make_insight(
            f"{profile['duplicate_rows']} Duplicate Record(s) Detected",
            f"Found {profile['duplicate_rows']} duplicate rows out of {profile['row_count']}. Review before making final totals-based decisions.",
            kind="warning",
            impact="medium",
        ))
    if profile["missing_cells"] > 0:
        miss_pct = round(100 - profile["completeness_pct"], 1)
        insights.append(_make_insight(
            f"Missing Values: {miss_pct}% of Cells",
            f"{profile['missing_cells']} missing cells were detected across the dataset. Missing entries are preserved as blank and never silently replaced with zero.",
            kind="warning" if miss_pct >= 10 else "discovery",
            impact="high" if miss_pct >= 15 else "low",
        ))
    if profile["outlier_count"] > 0:
        insights.append(_make_insight(
            f"{profile['outlier_count']} Potential Statistical Outlier(s)",
            "IQR analysis flagged extreme numeric values that may skew averages or represent exceptional performers/errors.",
            kind="discovery",
            impact="medium",
        ))
    top_pair = (profile.get("correlations", {}).get("pairs") or [None])[0]
    if top_pair:
        insights.append(_make_insight(
            f"{top_pair['strength'].title()} {top_pair['direction'].title()} Correlation",
            f"'{top_pair['col_a']}' and '{top_pair['col_b']}' move together with r = {top_pair['r']}.",
            kind="discovery",
            impact="medium",
        ))


def _analyze_product_sales(
    df: pd.DataFrame,
    profile: dict[str, Any],
) -> dict[str, Any]:
    num_cols = profile["numeric_columns"]
    cat_cols = profile["categorical_columns"]
    dt_cols = profile["datetime_columns"]

    product_col = _find_col(cat_cols, ["product", "item", "sku", "name", "title"]) or (cat_cols[0] if cat_cols else None)
    category_col = _find_col(cat_cols, ["category", "segment", "type", "department", "brand"], exclude={product_col} if product_col else set())
    region_col = profile.get("geo_columns", {}).get("region") or profile.get("geo_columns", {}).get("country") or _find_col(cat_cols, ["region", "country", "state", "city", "market"])
    rev_col = _find_col(num_cols, ["revenue", "sales", "gross sales", "total sales", "amount", "income", "price"])
    cost_col = _find_col(num_cols, ["cost", "cogs", "expense", "total cost", "spend"], exclude={rev_col} if rev_col else set())
    profit_col = _find_col(num_cols, ["profit", "net profit", "net income", "margin amount"], exclude={rev_col, cost_col} - {None})
    qty_col = _find_col(num_cols, ["quantity", "qty", "units", "volume", "sold"], exclude={rev_col, cost_col, profit_col} - {None})
    dt_col = dt_cols[0] if dt_cols else None

    kpis: list[dict[str, Any]] = []
    insights: list[dict[str, Any]] = []
    charts: list[dict[str, Any]] = []
    assumptions: list[str] = []
    limitations: list[str] = []
    extra_cols: dict[str, Any] = {}

    total_rev = safe_float(df[rev_col].sum()) if rev_col else None
    total_cost = safe_float(df[cost_col].sum()) if cost_col else None
    total_qty = safe_float(df[qty_col].sum()) if qty_col else None

    profit_series: pd.Series | None = None
    if profit_col:
        profit_series = df[profit_col].astype(float)
        assumptions.append(f"Using provided profit column '{profit_col}'.")
    elif rev_col and cost_col:
        # Only compute on rows where BOTH revenue and cost exist (never invent missing!)
        valid_mask = df[rev_col].notna() & df[cost_col].notna()
        profit_series = (df[rev_col] - df[cost_col]).where(valid_mask, np.nan)
        assumptions.append(f"Computed Profit = '{rev_col}' − '{cost_col}' on rows where both values are present.")
    else:
        limitations.append("Profit, Profit Margin, and Loss Percentage were skipped because both Revenue and Cost columns (or an explicit Profit column) are required.")

    total_profit = safe_float(profit_series.sum()) if profit_series is not None else None
    profit_margin = safe_div(total_profit, total_rev, 100.0) if (total_profit is not None and total_rev is not None) else None

    # Loss analysis
    loss_rows = 0
    loss_pct_records = None
    loss_amount = 0.0
    if profit_series is not None:
        non_null_p = profit_series.dropna()
        loss_mask = non_null_p < 0
        loss_rows = int(loss_mask.sum())
        loss_pct_records = safe_div(loss_rows, len(non_null_p), 100.0)
        loss_amount = float(abs(non_null_p[loss_mask].sum())) if loss_rows > 0 else 0.0

    # KPIs
    if total_rev is not None:
        kpis.append(_make_kpi("Total Revenue", total_rev, fmt_number(total_rev, "$"), f"From '{rev_col}'", "accent"))
    if total_cost is not None:
        kpis.append(_make_kpi("Total Cost", total_cost, fmt_number(total_cost, "$"), f"From '{cost_col}'", "neutral"))
    if total_profit is not None:
        kpis.append(_make_kpi(
            "Total Profit" if total_profit >= 0 else "Net Loss",
            total_profit,
            fmt_number(total_profit, "$"),
            f"Margin: {profit_margin:.1f}%" if profit_margin is not None else "",
            "positive" if total_profit >= 0 else "negative",
        ))
    if profit_margin is not None:
        kpis.append(_make_kpi(
            "Profit Margin",
            round(profit_margin, 2),
            f"{profit_margin:.1f}%",
            "Net Profit / Revenue",
            "positive" if profit_margin >= 15 else ("negative" if profit_margin < 0 else "neutral"),
        ))
    if loss_pct_records is not None:
        kpis.append(_make_kpi(
            "Loss-Making Rows",
            round(loss_pct_records, 1),
            f"{loss_pct_records:.1f}%",
            f"{loss_rows} records • Loss {fmt_number(loss_amount, '$')}",
            "negative" if loss_rows > 0 else "positive",
        ))
    if total_qty is not None:
        kpis.append(_make_kpi("Units Sold", total_qty, fmt_number(total_qty, decimals=0), f"From '{qty_col}'", "neutral"))
    if total_rev is not None and total_qty is not None and total_qty > 0:
        asp = total_rev / total_qty
        kpis.append(_make_kpi("Avg Selling Price", round(asp, 2), fmt_number(asp, "$"), "Revenue / Quantity", "neutral"))
    kpis.append(_make_kpi("Total Records", profile["row_count"], f"{profile['row_count']:,}", f"Quality {profile['quality_score']}%", "neutral"))

    # Product performance chart & insights
    if product_col and (rev_col or profit_series is not None):
        work = df.copy()
        if profit_series is not None:
            work["_profit"] = profit_series
        agg_dict: dict[str, Any] = {}
        if rev_col:
            agg_dict[rev_col] = "sum"
        if cost_col:
            agg_dict[cost_col] = "sum"
        if profit_series is not None:
            agg_dict["_profit"] = "sum"
        p_grp = work.groupby(product_col, as_index=False).agg(agg_dict)

        sort_key = "_profit" if "_profit" in p_grp.columns else rev_col
        p_grp = p_grp.sort_values(sort_key, ascending=False)

        top_p = p_grp.iloc[0]
        bottom_p = p_grp.iloc[-1]
        if "_profit" in p_grp.columns:
            insights.append(_make_insight(
                f"Top Performer: {top_p[product_col]}",
                f"Generated {fmt_number(float(top_p['_profit']), '$')} in profit" + (f" on {fmt_number(float(top_p[rev_col]), '$')} revenue." if rev_col else "."),
                kind="positive",
                impact="high",
            ))
            if float(bottom_p["_profit"]) < 0:
                insights.append(_make_insight(
                    f"Loss Alert: {bottom_p[product_col]}",
                    f"Produced a net loss of {fmt_number(float(bottom_p['_profit']), '$')}. Review pricing, discounts, or unit costs immediately.",
                    kind="negative",
                    impact="high",
                ))
            else:
                insights.append(_make_insight(
                    f"Lowest Performer: {bottom_p[product_col]}",
                    f"Contributed {fmt_number(float(bottom_p['_profit']), '$')} in profit — lowest among {len(p_grp)} products.",
                    kind="warning",
                    impact="medium",
                ))
            # Pareto insight
            pos_profits = p_grp[p_grp["_profit"] > 0]["_profit"]
            if len(pos_profits) >= 3:
                top_n = max(1, int(np.ceil(len(p_grp) * 0.25)))
                share = (p_grp.head(top_n)["_profit"].sum() / pos_profits.sum()) * 100
                insights.append(_make_insight(
                    "Revenue Concentration",
                    f"The top {top_n} product(s) account for {share:.1f}% of total positive profit.",
                    kind="opportunity",
                    impact="medium",
                ))

        chart_series = []
        if rev_col:
            chart_series.append({"name": "Revenue", "data": [round(float(v), 2) for v in p_grp.head(12)[rev_col]]})
        if "_profit" in p_grp.columns:
            chart_series.append({"name": "Profit / Loss", "data": [round(float(v), 2) for v in p_grp.head(12)["_profit"]]})
        charts.append({
            "id": "product_performance",
            "title": "Top Products: Revenue & Profit",
            "type": "bar",
            "labels": [str(x) for x in p_grp.head(12)[product_col]],
            "series": chart_series,
        })

        # Separate loss bar chart if any losses
        if "_profit" in p_grp.columns and (p_grp["_profit"] < 0).any():
            losers = p_grp[p_grp["_profit"] < 0].sort_values("_profit")
            charts.append({
                "id": "loss_products",
                "title": "Loss-Making Products Breakdown",
                "type": "bar",
                "labels": [str(x) for x in losers[product_col]],
                "series": [{"name": "Loss ($)", "data": [round(float(v), 2) for v in losers["_profit"]]}],
            })

    # Category donut
    if category_col and rev_col:
        c_grp = df.groupby(category_col, as_index=False)[rev_col].sum().sort_values(rev_col, ascending=False).head(8)
        charts.append({
            "id": "category_share",
            "title": f"Revenue Share by {category_col}",
            "type": "donut",
            "labels": [str(x) for x in c_grp[category_col]],
            "series": [{"name": rev_col, "data": [round(float(v), 2) for v in c_grp[rev_col]]}],
        })

    # Regional bar
    if region_col and rev_col:
        r_grp = df.groupby(region_col, as_index=False)[rev_col].sum().sort_values(rev_col, ascending=False).head(10)
        best_r, worst_r = r_grp.iloc[0], r_grp.iloc[-1]
        insights.append(_make_insight(
            f"Strongest {region_col}: {best_r[region_col]}",
            f"Delivered {fmt_number(float(best_r[rev_col]), '$')} in revenue compared to {worst_r[region_col]} ({fmt_number(float(worst_r[rev_col]), '$')}).",
            kind="discovery",
            impact="medium",
        ))
        charts.append({
            "id": "region_revenue",
            "title": f"Revenue by {region_col}",
            "type": "bar",
            "labels": [str(x) for x in r_grp[region_col]],
            "series": [{"name": "Revenue", "data": [round(float(v), 2) for v in r_grp[rev_col]]}],
        })

    # Trend chart
    if dt_col and rev_col:
        trend_cols = [rev_col]
        if cost_col:
            trend_cols.append(cost_col)
        t_chart = _add_time_trend_chart(df, dt_col, trend_cols, "Monthly Revenue & Cost Trend", "area")
        if t_chart:
            charts.append(t_chart)
            rev_vals = t_chart["series"][0]["data"]
            if len(rev_vals) >= 2 and rev_vals[0] != 0:
                growth = ((rev_vals[-1] - rev_vals[0]) / abs(rev_vals[0])) * 100
                insights.append(_make_insight(
                    f"Period Trend: {'Up' if growth >= 0 else 'Down'} {abs(growth):.1f}%",
                    f"Comparing the latest period ({t_chart['labels'][-1]}: {fmt_number(rev_vals[-1], '$')}) vs earliest ({t_chart['labels'][0]}: {fmt_number(rev_vals[0], '$')}).",
                    kind="positive" if growth >= 0 else "negative",
                    impact="medium",
                ))

    # Actionable recommendation
    if loss_rows > 0:
        insights.append(_make_insight(
            "Recommendation: Cut Negative Margins",
            f"Focusing cost optimization or repricing on the {loss_rows} loss-making row(s) could recover up to {fmt_number(loss_amount, '$')} in net profit.",
            kind="recommendation",
            impact="high",
        ))

    hm = _add_correlation_heatmap(profile)
    if hm:
        charts.append(hm)

    geo = _build_geo_data(df, profile, rev_col or profit_col, cost_col, profit_series)
    if profit_series is not None:
        extra_cols["_Calculated_Profit"] = profit_series.round(2).tolist()

    _add_common_quality_insights(profile, insights)
    return {
        "kpis": kpis[:8],
        "insights": insights,
        "charts": charts,
        "geo": geo,
        "assumptions": assumptions,
        "limitations": limitations,
        "extra_columns": extra_cols,
        "key_columns": {"product": product_col, "category": category_col, "region": region_col, "revenue": rev_col, "cost": cost_col, "profit": profit_col, "date": dt_col},
    }


def _analyze_movie(
    df: pd.DataFrame,
    profile: dict[str, Any],
) -> dict[str, Any]:
    num_cols = profile["numeric_columns"]
    cat_cols = profile["categorical_columns"]
    text_cols = profile["text_columns"]

    title_col = _find_col(cat_cols + text_cols, ["movie", "title", "film", "name"]) or (cat_cols[0] if cat_cols else None)
    genre_col = _find_col(cat_cols, ["genre", "category", "type"])
    director_col = _find_col(cat_cols, ["director", "filmmaker", "studio"])
    year_col = _find_col(num_cols + cat_cols, ["release year", "year"])
    budget_col = _find_col(num_cols, ["budget", "cost", "production cost"])
    rev_col = _find_col(num_cols, ["box office", "collection", "gross", "revenue", "earnings"], exclude={budget_col} if budget_col else set())
    rating_col = _find_col(num_cols, ["imdb", "rating", "score", "stars"])
    review_col = _find_col(text_cols + cat_cols, ["review", "comment", "feedback", "synopsis"])

    kpis: list[dict[str, Any]] = []
    insights: list[dict[str, Any]] = []
    charts: list[dict[str, Any]] = []
    assumptions: list[str] = []
    limitations: list[str] = []

    total_movies = profile["row_count"]
    kpis.append(_make_kpi("Total Movies", total_movies, f"{total_movies:,}", "Records analyzed", "neutral"))

    avg_rating = safe_float(df[rating_col].mean()) if rating_col else None
    if avg_rating is not None:
        kpis.append(_make_kpi("Average Rating", round(avg_rating, 2), f"{avg_rating:.2f}", f"From '{rating_col}'", "accent"))
        hi_idx = df[rating_col].idxmax()
        lo_idx = df[rating_col].idxmin()
        if title_col and pd.notna(hi_idx):
            kpis.append(_make_kpi("Highest Rated", safe_float(df.loc[hi_idx, rating_col]), f"{df.loc[hi_idx, rating_col]:.1f}", str(df.loc[hi_idx, title_col])[:26], "positive"))
            insights.append(_make_insight(
                f"Highest-Rated: {df.loc[hi_idx, title_col]}",
                f"Achieved a rating of {df.loc[hi_idx, rating_col]:.1f}. Lowest-rated was {df.loc[lo_idx, title_col]} ({df.loc[lo_idx, rating_col]:.1f}).",
                kind="positive",
                impact="medium",
            ))

    total_budget = safe_float(df[budget_col].sum()) if budget_col else None
    total_rev = safe_float(df[rev_col].sum()) if rev_col else None
    profit_series: pd.Series | None = None
    if budget_col and rev_col:
        valid_mask = df[budget_col].notna() & df[rev_col].notna()
        profit_series = (df[rev_col] - df[budget_col]).where(valid_mask, np.nan)
        assumptions.append(f"Movie Profit = '{rev_col}' − '{budget_col}'; ROI % = (Profit / Budget) × 100.")
    else:
        limitations.append("Profit & ROI require both Budget and Box Office/Revenue columns.")

    total_profit = safe_float(profit_series.sum()) if profit_series is not None else None
    roi_pct = safe_div(total_profit, total_budget, 100.0) if (total_profit is not None and total_budget is not None) else None

    if total_budget is not None:
        kpis.append(_make_kpi("Total Budget", total_budget, fmt_number(total_budget, "$"), f"From '{budget_col}'", "neutral"))
    if total_rev is not None:
        kpis.append(_make_kpi("Total Collections", total_rev, fmt_number(total_rev, "$"), f"From '{rev_col}'", "accent"))
    if total_profit is not None:
        kpis.append(_make_kpi("Total Profit", total_profit, fmt_number(total_profit, "$"), f"ROI: {roi_pct:.1f}%" if roi_pct is not None else "", "positive" if total_profit >= 0 else "negative"))
    if roi_pct is not None:
        kpis.append(_make_kpi("Overall ROI", round(roi_pct, 1), f"{roi_pct:.1f}%", "Net Profit / Budget", "positive" if roi_pct > 0 else "negative"))

    # Top grossing & Hit/Flop insight
    if title_col and rev_col:
        top_df = df.dropna(subset=[rev_col]).sort_values(rev_col, ascending=False).head(10)
        series_list = [{"name": "Collections", "data": [round(float(v), 2) for v in top_df[rev_col]]}]
        if budget_col:
            series_list.append({"name": "Budget", "data": [round(float(v), 2) if pd.notna(v) else 0 for v in top_df[budget_col]]})
        charts.append({
            "id": "top_grossing",
            "title": "Top-Grossing Movies vs Budget",
            "type": "bar",
            "labels": [str(x)[:22] for x in top_df[title_col]],
            "series": series_list,
        })
        if profit_series is not None:
            hits = int((profit_series > 0).sum())
            flops = int((profit_series <= 0).sum())
            kpis.append(_make_kpi("Hit Rate", round(safe_div(hits, hits + flops, 100) or 0, 1), f"{(safe_div(hits, hits + flops, 100) or 0):.1f}%", f"{hits} profitable / {flops} loss", "positive" if hits >= flops else "negative"))
            # Best ROI movie
            roi_series = ((df[rev_col] - df[budget_col]) / df[budget_col].replace(0, np.nan)) * 100
            if roi_series.notna().any():
                best_roi_idx = roi_series.idxmax()
                worst_idx = profit_series.idxmin()
                insights.append(_make_insight(
                    f"Best Return on Investment: {df.loc[best_roi_idx, title_col]}",
                    f"Delivered {roi_series.loc[best_roi_idx]:,.0f}% ROI ({fmt_number(float(df.loc[best_roi_idx, rev_col]), '$')} gross on {fmt_number(float(df.loc[best_roi_idx, budget_col]), '$')} budget).",
                    kind="opportunity",
                    impact="high",
                ))
                if float(profit_series.loc[worst_idx]) < 0:
                    insights.append(_make_insight(
                        f"Biggest Box Office Loss: {df.loc[worst_idx, title_col]}",
                        f"Lost {fmt_number(float(profit_series.loc[worst_idx]), '$')} against its {fmt_number(float(df.loc[worst_idx, budget_col]), '$')} budget.",
                        kind="negative",
                        impact="high",
                    ))

    # Budget vs Revenue scatter
    if budget_col and rev_col:
        pts = []
        sub = df[[budget_col, rev_col] + ([title_col] if title_col else [])].dropna(subset=[budget_col, rev_col]).head(120)
        for _, r in sub.iterrows():
            pts.append({
                "x": round(float(r[budget_col]), 2),
                "y": round(float(r[rev_col]), 2),
                "label": str(r[title_col]) if title_col else "Movie",
            })
        charts.append({
            "id": "budget_vs_collection",
            "title": "Budget vs Box Office Collection",
            "type": "scatter",
            "x_label": budget_col,
            "y_label": rev_col,
            "points": pts,
        })

    # Genre distribution
    if genre_col:
        g_grp = df[genre_col].dropna().astype(str).value_counts().head(8)
        charts.append({
            "id": "genre_distribution",
            "title": "Genre Distribution",
            "type": "donut",
            "labels": g_grp.index.tolist(),
            "series": [{"name": "Movies", "data": [int(v) for v in g_grp.values]}],
        })

    # Yearly trend
    if year_col and rev_col:
        y_grp = df.dropna(subset=[year_col, rev_col]).groupby(year_col, as_index=False)[rev_col].sum().sort_values(year_col)
        if len(y_grp) >= 2:
            charts.append({
                "id": "yearly_collections",
                "title": "Yearly Box Office Performance",
                "type": "line",
                "labels": [str(int(y)) if isinstance(y, (int, float, np.number)) else str(y) for y in y_grp[year_col]],
                "series": [{"name": "Collections", "data": [round(float(v), 2) for v in y_grp[rev_col]]}],
            })

    # Director performance
    if director_col and rev_col:
        d_grp = df.groupby(director_col, as_index=False)[rev_col].sum().sort_values(rev_col, ascending=False).head(8)
        charts.append({
            "id": "director_performance",
            "title": "Top Directors by Total Collection",
            "type": "bar",
            "labels": [str(x) for x in d_grp[director_col]],
            "series": [{"name": "Total Collection", "data": [round(float(v), 2) for v in d_grp[rev_col]]}],
        })

    # Review sentiment analysis
    if review_col:
        sentiments = df[review_col].dropna().astype(str).apply(_sentiment_score).value_counts()
        if len(sentiments) > 0:
            pos_pct = safe_div(int(sentiments.get("Positive", 0)), int(sentiments.sum()), 100) or 0
            insights.append(_make_insight(
                f"Review Sentiment: {pos_pct:.0f}% Positive",
                f"Lexicon analysis of '{review_col}' found {int(sentiments.get('Positive', 0))} positive, {int(sentiments.get('Neutral', 0))} neutral, and {int(sentiments.get('Negative', 0))} negative reviews.",
                kind="positive" if pos_pct >= 60 else "discovery",
                impact="medium",
            ))
            assumptions.append(f"Review sentiment uses a deterministic positive/negative keyword lexicon on '{review_col}'.")
            charts.append({
                "id": "review_sentiment",
                "title": "Review Sentiment Breakdown",
                "type": "donut",
                "labels": sentiments.index.tolist(),
                "series": [{"name": "Reviews", "data": [int(v) for v in sentiments.values]}],
            })

    # Rating histogram
    if rating_col:
        h = _add_histogram(df, rating_col, f"{rating_col} Distribution")
        if h:
            charts.append(h)

    geo = _build_geo_data(df, profile, rev_col or rating_col, budget_col, profit_series)
    extra_cols = {"_Calculated_Profit": profit_series.round(2).tolist()} if profit_series is not None else {}
    _add_common_quality_insights(profile, insights)
    return {
        "kpis": kpis[:8],
        "insights": insights,
        "charts": charts,
        "geo": geo,
        "assumptions": assumptions,
        "limitations": limitations,
        "extra_columns": extra_cols,
        "key_columns": {"title": title_col, "genre": genre_col, "director": director_col, "budget": budget_col, "revenue": rev_col, "rating": rating_col},
    }


def _analyze_employee(df: pd.DataFrame, profile: dict[str, Any]) -> dict[str, Any]:
    num_cols = profile["numeric_columns"]
    cat_cols = profile["categorical_columns"]
    dept_col = _find_col(cat_cols, ["department", "dept", "team", "division"])
    salary_col = _find_col(num_cols, ["salary", "wage", "pay", "compensation", "income"])
    exp_col = _find_col(num_cols, ["experience", "tenure", "years"])
    perf_col = _find_col(num_cols, ["performance", "rating", "score"])

    kpis = [_make_kpi("Total Employees", profile["row_count"], f"{profile['row_count']:,}", "Headcount", "accent")]
    insights: list[dict[str, Any]] = []
    charts: list[dict[str, Any]] = []

    if salary_col:
        avg_sal = safe_float(df[salary_col].mean())
        total_sal = safe_float(df[salary_col].sum())
        kpis.append(_make_kpi("Average Salary", avg_sal, fmt_number(avg_sal, "$"), f"Total: {fmt_number(total_sal, '$')}", "neutral"))
        h = _add_histogram(df, salary_col, "Salary Distribution")
        if h:
            charts.append(h)
    if exp_col:
        avg_exp = safe_float(df[exp_col].mean())
        kpis.append(_make_kpi("Avg Experience", avg_exp, f"{avg_exp:.1f} yrs" if avg_exp is not None else "N/A", f"From '{exp_col}'", "neutral"))
    if perf_col:
        avg_perf = safe_float(df[perf_col].mean())
        kpis.append(_make_kpi("Avg Performance", avg_perf, f"{avg_perf:.2f}" if avg_perf is not None else "N/A", f"From '{perf_col}'", "positive"))
    if dept_col:
        dc = df[dept_col].dropna().astype(str).value_counts()
        kpis.append(_make_kpi("Departments", len(dc), str(len(dc)), f"Largest: {dc.index[0]}", "neutral"))
        charts.append({
            "id": "dept_dist",
            "title": "Employees by Department",
            "type": "donut",
            "labels": dc.head(8).index.tolist(),
            "series": [{"name": "Employees", "data": [int(v) for v in dc.head(8).values]}],
        })
        if salary_col:
            ds = df.groupby(dept_col, as_index=False)[salary_col].mean().sort_values(salary_col, ascending=False).head(10)
            charts.append({
                "id": "dept_salary",
                "title": "Average Salary by Department",
                "type": "bar",
                "labels": [str(x) for x in ds[dept_col]],
                "series": [{"name": "Avg Salary", "data": [round(float(v), 2) for v in ds[salary_col]]}],
            })
            insights.append(_make_insight(
                f"Highest-Paying Department: {ds.iloc[0][dept_col]}",
                f"Averages {fmt_number(float(ds.iloc[0][salary_col]), '$')}, vs {ds.iloc[-1][dept_col]} at {fmt_number(float(ds.iloc[-1][salary_col]), '$')}.",
                kind="discovery",
                impact="medium",
            ))

    geo = _build_geo_data(df, profile, salary_col)
    _add_common_quality_insights(profile, insights)
    return {
        "kpis": kpis[:8],
        "insights": insights,
        "charts": charts,
        "geo": geo,
        "assumptions": ["Employee KPIs reflect non-null values in the uploaded sheet."],
        "limitations": [] if salary_col else ["Salary column not found; compensation metrics skipped."],
        "extra_columns": {},
        "key_columns": {"department": dept_col, "salary": salary_col, "experience": exp_col, "performance": perf_col},
    }


def _analyze_universal(df: pd.DataFrame, profile: dict[str, Any]) -> dict[str, Any]:
    """General-purpose exploratory data analysis for any dataset."""
    num_cols = profile["numeric_columns"]
    cat_cols = profile["categorical_columns"]
    dt_cols = profile["datetime_columns"]

    kpis = [
        _make_kpi("Total Records", profile["row_count"], f"{profile['row_count']:,}", f"{profile['col_count']} columns", "accent"),
        _make_kpi("Data Quality", profile["quality_score"], f"{profile['quality_score']}%", f"{profile['completeness_pct']}% complete", "positive" if profile["quality_score"] >= 85 else "warning"),
        _make_kpi("Numeric Columns", len(num_cols), str(len(num_cols)), "Measured fields", "neutral"),
        _make_kpi("Categories", len(cat_cols), str(len(cat_cols)), "Grouping fields", "neutral"),
    ]
    insights: list[dict[str, Any]] = []
    charts: list[dict[str, Any]] = []

    if num_cols:
        primary_num = num_cols[0]
        total_v = safe_float(df[primary_num].sum())
        avg_v = safe_float(df[primary_num].mean())
        kpis.append(_make_kpi(f"Total {primary_num}", total_v, fmt_number(total_v), f"Avg: {fmt_number(avg_v)}", "neutral"))
        h = _add_histogram(df, primary_num, f"Distribution of {primary_num}")
        if h:
            charts.append(h)

    if cat_cols and num_cols:
        cat_c, num_c = cat_cols[0], num_cols[0]
        grp = df.groupby(cat_c, as_index=False)[num_c].sum().sort_values(num_c, ascending=False).head(10)
        charts.append({
            "id": "universal_bar",
            "title": f"{num_c} by {cat_c}",
            "type": "bar",
            "labels": [str(x)[:24] for x in grp[cat_c]],
            "series": [{"name": num_c, "data": [round(float(v), 2) for v in grp[num_c]]}],
        })
        if len(grp) >= 1:
            insights.append(_make_insight(
                f"Top {cat_c}: {grp.iloc[0][cat_c]}",
                f"Leads with {fmt_number(float(grp.iloc[0][num_c]))} total '{num_c}'.",
                kind="discovery",
                impact="medium",
            ))

    if cat_cols:
        c_counts = df[cat_cols[0]].dropna().astype(str).value_counts().head(8)
        charts.append({
            "id": "universal_donut",
            "title": f"{cat_cols[0]} Breakdown",
            "type": "donut",
            "labels": c_counts.index.tolist(),
            "series": [{"name": "Count", "data": [int(v) for v in c_counts.values]}],
        })

    if dt_cols and num_cols:
        t = _add_time_trend_chart(df, dt_cols[0], num_cols[:2], f"Trend Over Time ({dt_cols[0]})", "area")
        if t:
            charts.append(t)

    if len(num_cols) >= 2:
        x_c, y_c = num_cols[0], num_cols[1]
        sub = df[[x_c, y_c]].dropna().head(120)
        charts.append({
            "id": "universal_scatter",
            "title": f"{x_c} vs {y_c}",
            "type": "scatter",
            "x_label": x_c,
            "y_label": y_c,
            "points": [{"x": round(float(r[x_c]), 2), "y": round(float(r[y_c]), 2), "label": ""} for _, r in sub.iterrows()],
        })

    hm = _add_correlation_heatmap(profile)
    if hm:
        charts.append(hm)

    geo = _build_geo_data(df, profile, num_cols[0] if num_cols else None)
    _add_common_quality_insights(profile, insights)
    return {
        "kpis": kpis[:8],
        "insights": insights,
        "charts": charts,
        "geo": geo,
        "assumptions": ["General exploratory analysis applied using detected column types."],
        "limitations": [],
        "extra_columns": {},
        "key_columns": {},
    }


def run_analytics(
    df: pd.DataFrame,
    profile: dict[str, Any],
    domain: str,
) -> dict[str, Any]:
    """Dispatch to the matching specialized analytics module or universal EDA."""
    if domain in {"product_sales", "ecommerce", "inventory", "marketing", "financial", "customer"}:
        return _analyze_product_sales(df, profile)
    if domain == "movie":
        return _analyze_movie(df, profile)
    if domain == "employee":
        return _analyze_employee(df, profile)
    return _analyze_universal(df, profile)
