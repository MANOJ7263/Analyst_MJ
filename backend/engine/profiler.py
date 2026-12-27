"""Data extraction & profiling engine for Analyst_MJ.

Strictly preserves the original dataset and builds a separate processed
representation for analysis. Never fabricates values or treats missing as zero.
"""

from __future__ import annotations

import io
import re
from typing import Any

import numpy as np
import pandas as pd

from .utils import normalize_col, safe_float

GEO_COUNTRY_HINTS = {"country", "nation", "market", "territory"}
GEO_STATE_HINTS = {"state", "province", "region", "zone", "division", "area"}
GEO_CITY_HINTS = {"city", "town", "metro", "location", "branch", "store"}
GEO_LAT_HINTS = {"lat", "latitude"}
GEO_LNG_HINTS = {"lng", "lon", "longitude"}

CURRENCY_RE = re.compile(r"^[\s\-\+]?[\$€£₹¥]?\s*[\d,]+(\.\d+)?\s*%?\s*$")

KNOWN_COUNTRIES = {
    "united states", "usa", "us", "united kingdom", "uk", "india", "canada",
    "germany", "france", "australia", "japan", "china", "brazil", "mexico",
    "spain", "italy", "south korea", "korea", "russia", "netherlands",
    "sweden", "norway", "switzerland", "singapore", "uae", "south africa",
    "indonesia", "turkey", "saudi arabia", "argentina", "poland", "belgium",
    "thailand", "vietnam", "malaysia", "philippines", "new zealand", "ireland",
    "portugal", "denmark", "finland", "austria", "greece", "egypt", "nigeria",
    "pakistan", "bangladesh", "colombia", "chile", "peru",
}


def read_spreadsheet(content: bytes, filename: str, sheet_name: str | None = None) -> tuple[pd.DataFrame, list[str], str]:
    """Read Excel (.xlsx/.xls) or CSV/TSV bytes safely without executing macros."""
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext in {"xlsx", "xls"}:
        engine = "openpyxl" if ext == "xlsx" else "xlrd"
        excel = pd.ExcelFile(io.BytesIO(content), engine=engine)
        sheets = [str(s) for s in excel.sheet_names]
        if not sheets:
            raise ValueError("The Excel workbook contains no readable sheets.")
        chosen = sheet_name if sheet_name in sheets else sheets[0]
        df = excel.parse(chosen)
        return df, sheets, chosen
    if ext in {"csv", "tsv", "txt"}:
        sep = "\t" if ext == "tsv" else None
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                text = content.decode(encoding)
                df = pd.read_csv(io.StringIO(text), sep=sep, engine="python")
                return df, ["Sheet1"], "Sheet1"
            except Exception:
                continue
        raise ValueError("Unable to decode the CSV file. Please save it as UTF-8 CSV and try again.")
    raise ValueError(f"Unsupported file format '.{ext}'. Please upload .xlsx, .xls, or .csv.")


def _clean_numeric_series(series: pd.Series) -> tuple[pd.Series | None, bool, bool]:
    """Attempt to parse a string/object series into numeric without mutating original."""
    if pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):
        return series.astype(float), False, False
    if not (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
        return None, False, False

    non_null = series.dropna().astype(str).str.strip()
    non_null = non_null[non_null != ""]
    if len(non_null) == 0:
        return None, False, False

    sample = non_null.head(120)
    matches = sample.apply(lambda v: bool(CURRENCY_RE.match(v))).mean()
    if matches < 0.78:
        return None, False, False

    has_currency = bool(sample.str.contains(r"[\$€£₹¥]", regex=True).any())
    has_percent = bool(sample.str.contains("%", regex=False).any())
    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace(r"[\$€£₹¥,%]", "", regex=True)
        .str.replace(" ", "", regex=False)
    )
    numeric = pd.to_numeric(cleaned, errors="coerce")
    # Distinguish original missing values
    numeric = numeric.where(series.notna() & (series.astype(str).str.strip() != ""), np.nan)
    return numeric.astype(float), has_currency, has_percent


def _try_parse_datetime(series: pd.Series) -> pd.Series | None:
    if pd.api.types.is_datetime64_any_dtype(series):
        return series
    if not (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
        return None
    non_null = series.dropna().astype(str).str.strip()
    if len(non_null) == 0:
        return None
    # Avoid parsing pure numbers as epoch timestamps
    if non_null.head(50).str.match(r"^\d+(\.\d+)?$").mean() > 0.7:
        return None
    # Require at least some date separator or month name
    sample = non_null.head(50)
    date_like = sample.str.contains(r"[-/]|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec", case=False, regex=True).mean()
    if date_like < 0.5:
        return None
    try:
        parsed = pd.to_datetime(series, errors="coerce", format="mixed")
    except TypeError:
        parsed = pd.to_datetime(series, errors="coerce")
    if parsed.notna().sum() / max(len(non_null), 1) >= 0.75:
        return parsed
    return None


def _detect_geo_role(col_name: str, series: pd.Series) -> str | None:
    norm = normalize_col(col_name)
    tokens = set(norm.split())
    if tokens & GEO_LAT_HINTS and pd.api.types.is_numeric_dtype(series):
        return "lat"
    if tokens & GEO_LNG_HINTS and pd.api.types.is_numeric_dtype(series):
        return "lng"
    if pd.api.types.is_numeric_dtype(series):
        return None
    non_null = series.dropna().astype(str).str.strip().str.lower()
    if len(non_null) == 0:
        return None
    # Check actual values for country recognition
    sample_match = non_null.head(100).isin(KNOWN_COUNTRIES).mean()
    if sample_match >= 0.35 or (tokens & GEO_COUNTRY_HINTS):
        return "country"
    if tokens & GEO_STATE_HINTS:
        return "region"
    if tokens & GEO_CITY_HINTS:
        return "city"
    return None


def build_processed_and_profile(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Build a separate processed DataFrame and full profiling summary."""
    # Clean header whitespace only on the copy; original stays untouched
    df = raw_df.copy()
    df.columns = [str(c).strip() if str(c).strip() != "" else f"Column_{i+1}" for i, c in enumerate(df.columns)]
    # Drop completely empty rows from analysis copy while counting them
    empty_rows = int(df.isna().all(axis=1).sum())
    df = df.dropna(how="all").reset_index(drop=True)

    row_count = int(len(df))
    col_count = int(len(df.columns))
    duplicate_count = int(df.duplicated().sum()) if row_count > 0 else 0

    columns_profile: list[dict[str, Any]] = []
    numeric_cols: list[str] = []
    categorical_cols: list[str] = []
    datetime_cols: list[str] = []
    text_cols: list[str] = []
    boolean_cols: list[str] = []
    geo_cols: dict[str, str] = {}
    currency_cols: list[str] = []

    total_cells = row_count * col_count
    total_missing = 0
    total_outliers = 0
    invalid_values = 0

    for col in df.columns:
        series = df[col]
        missing = int(series.isna().sum())
        if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
            blank_mask = series.astype(str).str.strip().isin({"", "nan", "null", "none", "N/A", "n/a", "-", "NA"})
            missing = int((series.isna() | blank_mask).sum())
        total_missing += missing
        non_null_count = max(row_count - missing, 0)
        missing_pct = round((missing / row_count) * 100, 2) if row_count > 0 else 0.0
        unique_count = int(series.dropna().nunique())

        col_info: dict[str, Any] = {
            "name": col,
            "missing": missing,
            "missing_pct": missing_pct,
            "unique": unique_count,
            "sample_values": [str(v)[:60] for v in series.dropna().head(4).tolist()],
        }

        if pd.api.types.is_bool_dtype(series):
            col_info["type"] = "boolean"
            boolean_cols.append(col)
            columns_profile.append(col_info)
            continue

        # Check numeric first (including currency strings)
        num_series, is_currency, is_percent = _clean_numeric_series(series)
        if num_series is not None and num_series.notna().sum() > 0:
            # Track coerced invalids
            if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
                coerced_invalid = int((series.notna() & (series.astype(str).str.strip() != "") & num_series.isna()).sum())
                invalid_values += coerced_invalid
                col_info["invalid"] = coerced_invalid
            df[col] = num_series
            col_info["type"] = "numeric"
            col_info["is_currency"] = is_currency or any(
                k in normalize_col(col) for k in ("revenue", "sales", "price", "cost", "profit", "budget", "salary", "income", "expense", "gross", "collection", "amount")
            )
            col_info["is_percent"] = is_percent
            if col_info["is_currency"]:
                currency_cols.append(col)

            valid = num_series.dropna()
            q1 = safe_float(valid.quantile(0.25))
            q3 = safe_float(valid.quantile(0.75))
            outlier_count = 0
            if q1 is not None and q3 is not None:
                iqr = q3 - q1
                if iqr > 0:
                    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
                    outlier_count = int(((valid < lower) | (valid > upper)).sum())
            total_outliers += outlier_count

            col_info["stats"] = {
                "sum": safe_float(valid.sum()),
                "mean": safe_float(valid.mean()),
                "median": safe_float(valid.median()),
                "min": safe_float(valid.min()),
                "max": safe_float(valid.max()),
                "std": safe_float(valid.std()) if len(valid) > 1 else 0.0,
                "q1": q1,
                "q3": q3,
                "outliers": outlier_count,
                "zeros": int((valid == 0).sum()),
                "negatives": int((valid < 0).sum()),
            }
            geo_role = _detect_geo_role(col, num_series)
            if geo_role in {"lat", "lng"}:
                geo_cols[geo_role] = col
                col_info["geo_role"] = geo_role
            numeric_cols.append(col)
            columns_profile.append(col_info)
            continue

        # Check datetime
        dt_series = _try_parse_datetime(series)
        if dt_series is not None and dt_series.notna().sum() > 0:
            df[col] = dt_series
            col_info["type"] = "datetime"
            col_info["stats"] = {
                "min": dt_series.min().strftime("%Y-%m-%d") if pd.notna(dt_series.min()) else None,
                "max": dt_series.max().strftime("%Y-%m-%d") if pd.notna(dt_series.max()) else None,
            }
            datetime_cols.append(col)
            columns_profile.append(col_info)
            continue

        # Check geographical text role
        geo_role = _detect_geo_role(col, series)
        if geo_role:
            geo_cols[geo_role] = col
            col_info["geo_role"] = geo_role

        # Distinguish free text vs categorical
        avg_len = float(series.dropna().astype(str).str.len().mean()) if non_null_count > 0 else 0.0
        norm_name = normalize_col(col)
        is_review_like = any(k in norm_name for k in ("review", "comment", "feedback", "description", "notes", "synopsis", "summary"))
        if is_review_like or (avg_len > 38 and unique_count > max(5, int(non_null_count * 0.4))):
            col_info["type"] = "text"
            text_cols.append(col)
        else:
            col_info["type"] = "categorical"
            top_vals = series.dropna().astype(str).value_counts().head(8)
            col_info["top_values"] = [{"value": str(k), "count": int(v)} for k, v in top_vals.items()]
            categorical_cols.append(col)

        columns_profile.append(col_info)

    # Correlation matrix (up to top 10 numeric columns)
    corr_matrix: dict[str, Any] = {"columns": [], "pairs": [], "matrix": []}
    corr_cols = [c for c in numeric_cols if c not in {geo_cols.get("lat"), geo_cols.get("lng")}][:10]
    if len(corr_cols) >= 2 and row_count >= 3:
        cdf = df[corr_cols].corr().fillna(0.0)
        corr_matrix["columns"] = corr_cols
        corr_matrix["matrix"] = [
            [i, j, round(float(cdf.iloc[i, j]), 3)]
            for i in range(len(corr_cols))
            for j in range(len(corr_cols))
        ]
        pairs = []
        for i in range(len(corr_cols)):
            for j in range(i + 1, len(corr_cols)):
                r = float(cdf.iloc[i, j])
                if abs(r) >= 0.45:
                    pairs.append({
                        "col_a": corr_cols[i],
                        "col_b": corr_cols[j],
                        "r": round(r, 3),
                        "direction": "positive" if r > 0 else "negative",
                        "strength": "strong" if abs(r) >= 0.7 else "moderate",
                    })
        pairs.sort(key=lambda x: abs(x["r"]), reverse=True)
        corr_matrix["pairs"] = pairs[:8]

    completeness = round(((total_cells - total_missing) / total_cells) * 100, 1) if total_cells > 0 else 0.0
    quality_score = max(
        0.0,
        min(
            100.0,
            round(
                completeness
                - min(15.0, (duplicate_count / max(row_count, 1)) * 100)
                - min(10.0, (invalid_values / max(total_cells, 1)) * 200),
                1,
            ),
        ),
    )

    profile = {
        "row_count": row_count,
        "col_count": col_count,
        "empty_rows_ignored": empty_rows,
        "missing_cells": total_missing,
        "completeness_pct": completeness,
        "duplicate_rows": duplicate_count,
        "invalid_values": invalid_values,
        "outlier_count": total_outliers,
        "quality_score": quality_score,
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "datetime_columns": datetime_cols,
        "text_columns": text_cols,
        "boolean_columns": boolean_cols,
        "currency_columns": currency_cols,
        "geo_columns": geo_cols,
        "columns": columns_profile,
        "correlations": corr_matrix,
    }
    return df, profile
