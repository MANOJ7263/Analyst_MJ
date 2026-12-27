"""Safe JSON serialization & formatting helpers for Analyst_MJ."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd


def safe_float(value: Any, default: float | None = None) -> float | None:
    """Convert to finite float or return default (never emits NaN/Inf)."""
    if value is None:
        return default
    try:
        if pd.isna(value):
            return default
        f = float(value)
        if math.isnan(f) or math.isinf(f):
            return default
        return f
    except (TypeError, ValueError):
        return default


def safe_div(numerator: float | None, denominator: float | None, scale: float = 1.0) -> float | None:
    """Division-by-zero safe helper."""
    if numerator is None or denominator is None or denominator == 0:
        return None
    val = (numerator / denominator) * scale
    if math.isnan(val) or math.isinf(val):
        return None
    return val


def sanitize_for_json(obj: Any) -> Any:
    """Recursively replace NaN/Inf/numpy/Timestamp values with JSON-safe primitives."""
    if obj is None:
        return None
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        f = float(obj)
        if math.isnan(f) or math.isinf(f):
            return None
        return round(f, 6)
    if isinstance(obj, (pd.Timestamp, np.datetime64)):
        try:
            if pd.isna(obj):
                return None
            return pd.Timestamp(obj).isoformat()
        except Exception:
            return str(obj)
    if isinstance(obj, dict):
        return {str(k): sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize_for_json(v) for v in obj]
    try:
        if pd.isna(obj):
            return None
    except (TypeError, ValueError):
        pass
    return obj


def fmt_number(value: float | None, prefix: str = "", suffix: str = "", decimals: int = 2) -> str:
    """Human-readable number formatting."""
    if value is None:
        return "N/A"
    abs_val = abs(value)
    sign = "-" if value < 0 else ""
    if abs_val >= 1_000_000_000:
        return f"{sign}{prefix}{abs_val / 1_000_000_000:.2f}B{suffix}"
    if abs_val >= 1_000_000:
        return f"{sign}{prefix}{abs_val / 1_000_000:.2f}M{suffix}"
    if abs_val >= 1_000:
        return f"{sign}{prefix}{abs_val / 1_000:.1f}K{suffix}"
    if decimals == 0 or abs_val == int(abs_val):
        return f"{sign}{prefix}{int(round(abs_val)):,}{suffix}"
    return f"{sign}{prefix}{abs_val:,.{decimals}f}{suffix}"


def normalize_col(name: str) -> str:
    """Normalize a column header for fuzzy matching."""
    return (
        str(name)
        .strip()
        .lower()
        .replace("_", " ")
        .replace("-", " ")
        .replace("/", " ")
        .replace("(", " ")
        .replace(")", " ")
        .replace("$", "")
        .replace("%", " pct ")
    )
