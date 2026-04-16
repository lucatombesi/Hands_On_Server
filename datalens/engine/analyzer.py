"""Stateless analysis functions: descriptive stats, missing values, value counts."""

import math

import numpy as np
import pandas as pd


def descriptive_stats(df: pd.DataFrame) -> list[dict]:
    """Compute descriptive statistics for each column.

    For numeric columns: count, mean, std, min, max, median, skewness, kurtosis, quartiles.
    For non-numeric columns: count, unique, top value, frequency.
    """
    results = []

    for col in df.columns:
        series = df[col]
        dtype = str(series.dtype)
        base = {"column": col, "dtype": dtype, "total_count": len(series), "non_null_count": int(series.count())}

        if pd.api.types.is_numeric_dtype(series):
            desc = series.describe()
            skew = series.skew()
            kurt = series.kurtosis()
            stats = {
                **base,
                "type": "numeric",
                "mean": _safe_float(desc.get("mean")),
                "std": _safe_float(desc.get("std")),
                "min": _safe_float(desc.get("min")),
                "max": _safe_float(desc.get("max")),
                "median": _safe_float(series.median()),
                "q25": _safe_float(desc.get("25%")),
                "q50": _safe_float(desc.get("50%")),
                "q75": _safe_float(desc.get("75%")),
                "skewness": _safe_float(skew),
                "kurtosis": _safe_float(kurt),
            }
        else:
            unique_count = series.nunique()
            top_value = series.mode().iloc[0] if not series.mode().empty else None
            top_freq = int(series.value_counts().iloc[0]) if not series.value_counts().empty else 0
            stats = {
                **base,
                "type": "categorical",
                "unique_count": unique_count,
                "top_value": str(top_value) if top_value is not None else None,
                "top_frequency": top_freq,
            }

        results.append(stats)

    return results


def missing_values_report(df: pd.DataFrame) -> list[dict]:
    """Generate a missing values report for each column."""
    total_rows = len(df)
    results = []

    for col in df.columns:
        missing_count = int(df[col].isna().sum())
        missing_percent = round((missing_count / total_rows) * 100, 2) if total_rows > 0 else 0.0
        results.append({
            "column": col,
            "missing_count": missing_count,
            "missing_percent": missing_percent,
            "total_rows": total_rows,
        })

    return results


def value_counts_for_column(df: pd.DataFrame, column: str, top_n: int = 50) -> dict:
    """Compute value counts for a single column.

    Returns the top N values with counts and percentages.
    If the column has more than top_n unique values, sets truncated=True.
    """
    if column not in df.columns:
        raise KeyError(f"Column '{column}' does not exist in the dataset")

    series = df[column].dropna()
    total = len(series)
    vc = series.value_counts()
    unique_count = len(vc)
    truncated = unique_count > top_n

    values = []
    for value, count in vc.head(top_n).items():
        values.append({
            "value": str(value),
            "count": int(count),
            "percent": round((count / total) * 100, 2) if total > 0 else 0.0,
        })

    return {
        "column": column,
        "total_non_null": total,
        "unique_count": unique_count,
        "truncated": truncated,
        "values": values,
    }


def _safe_float(value) -> float | None:
    """Convert a numeric value to float, returning None for NaN/inf."""
    if value is None:
        return None
    try:
        f = float(value)
        if math.isnan(f) or math.isinf(f):
            return None
        return round(f, 4)
    except (TypeError, ValueError):
        return None
