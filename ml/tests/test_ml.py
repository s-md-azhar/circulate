"""Pytest suite for Circulate ML feature engineering, API validation, and inference."""
from __future__ import annotations

import csv
from pathlib import Path

from fastapi.testclient import TestClient

from app.features import normalize_brand, normalize_text, split_category
from app.main import app

FIXTURE_CSV = Path(__file__).resolve().parent / "fixtures" / "sample_5k.csv"


def test_feature_helpers() -> None:
    assert split_category("Women/Tops & Blouses/Blouse") == ("Women", "Tops & Blouses", "Blouse")
    assert split_category("Electronics") == ("Electronics", "missing", "missing")
    assert split_category("") == ("missing", "missing", "missing")
    assert normalize_brand("  ") == "unknown"
    assert normalize_brand("Nintendo") == "Nintendo"
    assert normalize_text("Jacket", "No description yet") == "Jacket"


def test_sample_5k_fixture_exists() -> None:
    assert FIXTURE_CSV.exists(), "sample_5k.csv fixture must exist for CI tests"
    with FIXTURE_CSV.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 100
    assert {"name", "item_condition_id", "category_name", "brand_name", "price", "shipping"}.issubset(
        rows[0].keys()
    )


def test_health_and_model_info() -> None:
    with TestClient(app) as client:
        health_resp = client.get("/health")
        assert health_resp.status_code == 200
        health_data = health_resp.json()
        assert health_data["status"] == "ok"
        assert health_data["model_loaded"] is True

        info_resp = client.get("/model-info")
        assert info_resp.status_code == 200
        info = info_resp.json()
        assert info["version"]
        assert info["rmsle"] > 0
        assert info["training_rows"] > 0
        assert info["feature_count"] > 0
        assert info["data_source"] in {"mercari-kaggle", "synthetic data"}


def test_predict_valid_and_sample_rows() -> None:
    with TestClient(app) as client:
        resp = client.post(
            "/predict",
            json={
                "name": "Apple AirPods Pro 2nd Gen",
                "item_description": "Clean MagSafe USB-C charging case with original box",
                "category_name": "Electronics/Cell Phones & Accessories/Headsets",
                "brand_name": "Apple",
                "item_condition_id": 2,
                "shipping": 1,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["suggested_price"] >= 1.0
        assert body["low"] <= body["suggested_price"] <= body["high"]
        assert body["model_version"]

        # Verify prediction works cleanly on real sample rows from sample_5k.csv
        with FIXTURE_CSV.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                if idx >= 5:
                    break
                r = client.post(
                    "/predict",
                    json={
                        "name": row["name"] or "Item",
                        "item_description": row.get("item_description", ""),
                        "category_name": row.get("category_name", ""),
                        "brand_name": row.get("brand_name", "unknown") or "unknown",
                        "item_condition_id": int(float(row.get("item_condition_id") or 3)),
                        "shipping": int(float(row.get("shipping") or 0)),
                    },
                )
                assert r.status_code == 200
                assert r.json()["suggested_price"] >= 1.0


def test_predict_validation_errors() -> None:
    with TestClient(app) as client:
        # Blank name
        r1 = client.post("/predict", json={"name": "   ", "item_condition_id": 2})
        assert r1.status_code == 422

        # Condition out of 1..5 range
        r2 = client.post("/predict", json={"name": "Jacket", "item_condition_id": 9})
        assert r2.status_code == 422

        # Shipping out of 0..1 range
        r3 = client.post("/predict", json={"name": "Jacket", "shipping": 2})
        assert r3.status_code == 422


def test_metrics_endpoint() -> None:
    with TestClient(app) as client:
        client.post("/predict", json={"name": "Nike Running Shoes", "brand_name": "Nike"})
        m = client.get("/metrics")
        assert m.status_code == 200
        text = m.text
        assert "ml_predictions_total" in text
        assert "ml_prediction_duration_seconds" in text
        assert "ml_input_length_chars" in text
