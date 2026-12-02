"""Shared feature engineering helpers for training and online inference."""
from __future__ import annotations

from collections.abc import Iterable

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import OneHotEncoder

NO_DESCRIPTION_PLACEHOLDER = "no description yet"


def normalize_text(name: str | None, description: str | None) -> str:
    """Combine listing title and description into a clean single text field."""
    title = (name or "").strip()
    desc = (description or "").strip()
    if desc.lower() == NO_DESCRIPTION_PLACEHOLDER:
        desc = ""
    if title and desc:
        return f"{title} {desc}"
    return title or desc


def split_category(category_name: str | None) -> tuple[str, str, str]:
    """Split Mercari hierarchical category ('A/B/C') into exactly 3 levels."""
    raw = (category_name or "").strip()
    if not raw:
        return ("missing", "missing", "missing")
    parts = [p.strip() for p in raw.split("/") if p.strip()]
    cat1 = parts[0] if len(parts) > 0 else "missing"
    cat2 = parts[1] if len(parts) > 1 else "missing"
    cat3 = parts[2] if len(parts) > 2 else "missing"
    return (cat1, cat2, cat3)


def normalize_brand(brand_name: str | None) -> str:
    """Fill missing/empty brand names with 'unknown'."""
    val = (brand_name or "").strip()
    return val if val else "unknown"


def build_feature_matrix(
    records: Iterable[dict[str, object]],
    text_vectorizer: TfidfVectorizer,
    cat_encoder: OneHotEncoder,
    fit: bool = False,
) -> csr_matrix:
    """Build sparse float32 feature matrix matching Mercari training schema."""
    texts: list[str] = []
    cat_rows: list[list[str]] = []
    ship_vals: list[float] = []

    for rec in records:
        texts.append(
            normalize_text(
                str(rec.get("name") or ""),
                str(rec.get("item_description") or ""),
            )
        )
        cat1, cat2, cat3 = split_category(
            None if rec.get("category_name") is None else str(rec.get("category_name"))
        )
        brand = normalize_brand(
            None if rec.get("brand_name") is None else str(rec.get("brand_name"))
        )
        cond_raw = rec.get("item_condition_id", 3)
        try:
            cond = int(cond_raw) if cond_raw is not None else 3
        except (TypeError, ValueError):
            cond = 3
        cond = min(max(cond, 1), 5)
        cat_rows.append([cat1, cat2, cat3, brand, str(cond)])

        ship_raw = rec.get("shipping", 0)
        try:
            ship = 1.0 if int(ship_raw) != 0 else 0.0
        except (TypeError, ValueError):
            ship = 1.0 if bool(ship_raw) else 0.0
        ship_vals.append(ship)

    if fit:
        x_text = text_vectorizer.fit_transform(texts)
        x_cat = cat_encoder.fit_transform(cat_rows)
    else:
        x_text = text_vectorizer.transform(texts)
        x_cat = cat_encoder.transform(cat_rows)

    x_ship = csr_matrix(np.asarray(ship_vals, dtype=np.float32).reshape(-1, 1))
    return hstack([x_text, x_cat, x_ship], format="csr", dtype=np.float32)
