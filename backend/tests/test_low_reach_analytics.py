"""Tests for Low Target Audience Reach Analytics & AI Optimization."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.agents.analytics_optimizer_agent import (
    SIMULATED_DATA_LABEL,
    SIMULATED_PROJECTION_LABEL,
    analyze_low_reach_and_optimize,
    calculate_audience_reach_pct,
    calculate_ctr_pct,
    calculate_low_reach_kpis,
)
from app.config.settings import get_settings
from app.data.demo_data import HARI_TSHIRT_LOW_REACH_SCENARIO
from app.database.db import init_db
from app.main import create_app


@pytest.fixture()
def api_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_file = tmp_path / "low_reach_test.db"
    chroma_dir = tmp_path / "low_reach_chroma"
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    monkeypatch.setenv("CHROMA_PERSIST_DIR", str(chroma_dir))
    monkeypatch.setenv("LLM_MODE", "offline")

    get_settings.cache_clear()
    init_db(db_file)
    app = create_app()

    with TestClient(app) as client:
        yield client

    get_settings.cache_clear()


def test_ctr_calculation_and_edge_cases() -> None:
    assert calculate_ctr_pct(250, 10000) == 2.5
    assert calculate_ctr_pct(880, 22000) == 4.0
    assert calculate_ctr_pct(0, 0) == 0.0
    with pytest.raises(ValueError):
        calculate_ctr_pct(-10, 1000)
    with pytest.raises(ValueError):
        calculate_ctr_pct(10, -1000)


def test_audience_reach_calculation_and_edge_cases() -> None:
    assert calculate_audience_reach_pct(3500, 10000) == 35.0
    assert calculate_audience_reach_pct(7200, 10000) == 72.0
    # Capped at 100% if unique count equals total pool
    assert calculate_audience_reach_pct(10000, 10000) == 100.0
    with pytest.raises(ValueError):
        calculate_audience_reach_pct(-1, 10000)
    with pytest.raises(ValueError):
        calculate_audience_reach_pct(100, 0)


def test_low_reach_kpi_calculations_hari_tshirt_store() -> None:
    result = calculate_low_reach_kpis(HARI_TSHIRT_LOW_REACH_SCENARIO)
    metrics = result["metrics"]
    assert metrics["unique_audience_reached"] == 3500
    assert metrics["total_target_audience_count"] == 10000
    assert metrics["audience_reach_pct"] == 35.0
    assert metrics["impressions"] == 10000
    assert metrics["clicks"] == 250
    assert metrics["ctr_pct"] == 2.5
    assert metrics["customer_enquiries"] == 40
    assert metrics["conversion_progress_pct"] == 20.0
    assert metrics["budget_spent"] == 3000.0
    assert metrics["total_budget"] == 10000.0
    assert metrics["cost_per_enquiry"] == 75.0
    assert result["low_reach_detected"] is True
    assert len(result["kpis"]) == 8
    assert len(result["detected_issues"]) >= 5


def test_optimization_recommendations_and_simulated_labels(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_MODE", "offline")
    get_settings.cache_clear()

    response = analyze_low_reach_and_optimize(HARI_TSHIRT_LOW_REACH_SCENARIO)

    assert response.data_status == "SIMULATED"
    assert response.data_label == SIMULATED_DATA_LABEL
    assert response.projection_label == SIMULATED_PROJECTION_LABEL
    assert response.recommendation_source == "RULE_BASED_FALLBACK"
    assert "fallback" in response.recommendation_source_label.lower()

    assert len(response.recommendations) == 6
    combined_text = " ".join(
        f"{r.title} {r.detected_problem} {r.suggested_improvement} {r.reason} {r.expected_impact}"
        for r in response.recommendations
    )
    assert "Coimbatore" in combined_text
    assert "College students" in combined_text or "college students" in combined_text
    assert "35.0%" in combined_text
    assert "2.50%" in combined_text
    assert "40" in combined_text
    assert "Instagram" in combined_text
    assert "Facebook" in combined_text
    assert "estimate" in combined_text.lower()

    # Before vs After simulated comparison consistency
    reach_row = next(c for c in response.comparison if c.metric_name == "Audience Reach")
    assert reach_row.before_value == 35.0
    assert reach_row.after_projected_value == 72.0
    ctr_row = next(c for c in response.comparison if c.metric_name == "CTR")
    assert ctr_row.before_value == 2.5
    assert ctr_row.after_projected_value == 4.0
    enq_row = next(c for c in response.comparison if c.metric_name == "Customer Enquiries")
    assert enq_row.before_value == 40.0
    assert enq_row.after_projected_value == 150.0


def test_recommendations_adapt_to_changed_metrics(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_MODE", "offline")
    get_settings.cache_clear()

    custom_input = HARI_TSHIRT_LOW_REACH_SCENARIO.model_copy(
        update={
            "unique_audience_reached": 5000,
            "impressions": 20000,
            "clicks": 600,
            "customer_enquiries": 95,
            "budget_spent": 6500.0,
        }
    )
    response = analyze_low_reach_and_optimize(custom_input)
    assert response.metrics["audience_reach_pct"] == 50.0
    assert response.metrics["ctr_pct"] == 3.0
    geo_rec = next(r for r in response.recommendations if r.id == "geo-targeting")
    creative_rec = next(r for r in response.recommendations if r.id == "creative-refresh")
    assert "50.0%" in geo_rec.detected_problem
    assert "3.00%" in creative_rec.detected_problem


def test_low_reach_sample_and_optimize_api_endpoints(api_client: TestClient) -> None:
    sample_resp = api_client.get("/api/v1/workflows/analytics/low-reach-sample")
    assert sample_resp.status_code == 200
    body = sample_resp.json()
    assert body["data_label"] == SIMULATED_DATA_LABEL
    assert body["projection_label"] == SIMULATED_PROJECTION_LABEL
    assert body["metrics"]["audience_reach_pct"] == 35.0
    assert body["metrics"]["ctr_pct"] == 2.5

    # Invalid: missing required fields
    missing_resp = api_client.post("/api/v1/workflows/analytics/low-reach-optimize", json={})
    assert missing_resp.status_code == 422

    # Invalid: clicks > impressions
    bad_clicks = {
        **HARI_TSHIRT_LOW_REACH_SCENARIO.model_dump(),
        "impressions": 100,
        "clicks": 500,
    }
    resp_clicks = api_client.post("/api/v1/workflows/analytics/low-reach-optimize", json=bad_clicks)
    assert resp_clicks.status_code == 422

    # Invalid: unique_audience_reached > total_target_audience_count
    bad_reach = {
        **HARI_TSHIRT_LOW_REACH_SCENARIO.model_dump(),
        "total_target_audience_count": 1000,
        "unique_audience_reached": 2000,
    }
    resp_reach = api_client.post("/api/v1/workflows/analytics/low-reach-optimize", json=bad_reach)
    assert resp_reach.status_code == 422

    # Invalid: negative budget spent
    bad_budget = {
        **HARI_TSHIRT_LOW_REACH_SCENARIO.model_dump(),
        "budget_spent": -100.0,
    }
    resp_budget = api_client.post("/api/v1/workflows/analytics/low-reach-optimize", json=bad_budget)
    assert resp_budget.status_code == 422

    # Invalid: Instagram + Facebook share > 100%
    bad_share = {
        **HARI_TSHIRT_LOW_REACH_SCENARIO.model_dump(),
        "instagram_budget_share_pct": 80.0,
        "facebook_budget_share_pct": 40.0,
    }
    resp_share = api_client.post("/api/v1/workflows/analytics/low-reach-optimize", json=bad_share)
    assert resp_share.status_code == 422
