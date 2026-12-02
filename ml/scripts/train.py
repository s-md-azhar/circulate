"""Train Ridge regression price-suggestion model on Mercari dataset.

Run from repo root or ml/:
    python ml/scripts/train.py
"""
from __future__ import annotations

import gc
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder

ML_DIR = Path(__file__).resolve().parents[1]
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from app.features import build_feature_matrix  # noqa: E402
from scripts.download_data import TARGET_TSV, ensure_dataset  # noqa: E402

ARTIFACTS_DIR = ML_DIR / "artifacts"
ARTIFACT_PATH = ARTIFACTS_DIR / "price_model.joblib"
MODEL_INFO_PATH = ARTIFACTS_DIR / "model-info.json"
SAMPLE_5K_PATH = ML_DIR / "tests" / "fixtures" / "sample_5k.csv"

SAMPLE_ROWS = 400_000
RANDOM_SEED = 42
MAX_TFIDF_FEATURES = 100_000
MODEL_VERSION = "ridge-v1.0.0"


def load_mercari_tsv(path: Path) -> pd.DataFrame:
    """Load only needed columns with low-memory dtypes and drop price <= 0."""
    usecols = [
        "name",
        "item_condition_id",
        "category_name",
        "brand_name",
        "price",
        "shipping",
        "item_description",
    ]
    dtypes = {
        "name": "string",
        "item_condition_id": "float32",
        "category_name": "string",
        "brand_name": "string",
        "price": "float32",
        "shipping": "float32",
        "item_description": "string",
    }
    df = pd.read_csv(
        path,
        sep="\t",
        usecols=usecols,
        dtype=dtypes,
        na_filter=True,
        on_bad_lines="skip",
        engine="c",
    )
    df = df.dropna(subset=["price"])
    df = df[df["price"] > 0].copy()
    df["item_condition_id"] = df["item_condition_id"].fillna(3).clip(1, 5).astype("int8")
    df["shipping"] = df["shipping"].fillna(0).astype("int8")
    df["name"] = df["name"].fillna("")
    df["category_name"] = df["category_name"].fillna("")
    df["brand_name"] = df["brand_name"].fillna("")
    df["item_description"] = df["item_description"].fillna("")
    return df


def df_to_records(df: pd.DataFrame) -> list[dict[str, object]]:
    """Convert DataFrame columns cleanly into dicts without Python overhead."""
    return [
        {
            "name": name,
            "item_description": desc,
            "category_name": cat,
            "brand_name": brand,
            "item_condition_id": int(cond),
            "shipping": int(ship),
        }
        for name, desc, cat, brand, cond, ship in zip(
            df["name"].tolist(),
            df["item_description"].tolist(),
            df["category_name"].tolist(),
            df["brand_name"].tolist(),
            df["item_condition_id"].tolist(),
            df["shipping"].tolist(),
            strict=True,
        )
    ]


def train() -> None:
    t0 = time.perf_counter()
    data_source = ensure_dataset()
    print(f"[1/6] Loading dataset from {TARGET_TSV} (source={data_source})...")
    df = load_mercari_tsv(TARGET_TSV)
    total_valid_rows = len(df)
    print(f"      Loaded {total_valid_rows:,} valid rows (price > 0).")

    SAMPLE_5K_PATH.parent.mkdir(parents=True, exist_ok=True)
    sample_5k = df.sample(n=min(5_000, len(df)), random_state=RANDOM_SEED)
    sample_5k.to_csv(SAMPLE_5K_PATH, index=False)
    print(f"[2/6] Saved {len(sample_5k):,}-row test fixture -> {SAMPLE_5K_PATH}")

    if len(df) > SAMPLE_ROWS:
        df = df.sample(n=SAMPLE_ROWS, random_state=RANDOM_SEED).reset_index(drop=True)
    gc.collect()
    sample_count = len(df)

    train_df, val_df = train_test_split(df, test_size=0.10, random_state=RANDOM_SEED)
    del df
    gc.collect()
    print(
        f"[3/6] Split sample ({sample_count:,} rows): "
        f"train={len(train_df):,}, holdout={len(val_df):,}."
    )

    text_vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=MAX_TFIDF_FEATURES,
        min_df=2,
        sublinear_tf=True,
        dtype=np.float32,
    )
    cat_encoder = OneHotEncoder(
        handle_unknown="ignore",
        min_frequency=3,
        dtype=np.float32,
    )

    print("[4/6] Vectorizing features (float32 sparse CSR)...")
    train_records = df_to_records(train_df)
    y_train = np.log1p(train_df["price"].to_numpy(dtype=np.float32))
    del train_df
    gc.collect()

    x_train = build_feature_matrix(train_records, text_vectorizer, cat_encoder, fit=True)
    del train_records
    gc.collect()

    val_records = df_to_records(val_df)
    y_val = np.log1p(val_df["price"].to_numpy(dtype=np.float32))
    del val_df
    gc.collect()

    x_val = build_feature_matrix(val_records, text_vectorizer, cat_encoder, fit=False)
    del val_records
    gc.collect()

    feature_count = int(x_train.shape[1])
    print(f"      Feature matrix shape: {x_train.shape} (nnz={x_train.nnz:,})")

    print("[5/6] Fitting Ridge regression (solver=lsqr, alpha=3.0)...")
    model = Ridge(alpha=3.0, solver="lsqr", tol=1e-3, max_iter=1000, random_state=RANDOM_SEED)
    model.fit(x_train, y_train)
    del x_train, y_train
    gc.collect()

    y_pred_log = np.clip(model.predict(x_val), 0.0, None)
    residuals = y_val - y_pred_log
    rmsle = float(np.sqrt(np.mean(residuals**2)))
    residual_std = float(np.std(residuals))
    print(f"      Holdout RMSLE = {rmsle:.5f} (residual_std={residual_std:.5f})")

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    bundle = {
        "text_vectorizer": text_vectorizer,
        "cat_encoder": cat_encoder,
        "model": model,
        "version": MODEL_VERSION,
        "rmsle": rmsle,
        "residual_std": residual_std,
    }
    joblib.dump(bundle, ARTIFACT_PATH, compress=3)
    size_mb = ARTIFACT_PATH.stat().st_size / (1024 * 1024)
    print(f"[6/6] Saved artifact -> {ARTIFACT_PATH} ({size_mb:.2f} MB)")
    if size_mb >= 50.0:
        raise RuntimeError(f"Artifact exceeds 50MB limit: {size_mb:.2f} MB")

    info = {
        "version": MODEL_VERSION,
        "trained_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rmsle": round(rmsle, 5),
        "training_rows": int(sample_count * 0.9),
        "holdout_rows": int(sample_count * 0.1),
        "total_dataset_rows": total_valid_rows,
        "feature_count": feature_count,
        "data_source": data_source,
        "artifact_size_mb": round(size_mb, 2),
        "residual_std": round(residual_std, 5),
        "train_duration_sec": round(time.perf_counter() - t0, 2),
    }
    MODEL_INFO_PATH.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Model info written -> {MODEL_INFO_PATH}")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    train()
