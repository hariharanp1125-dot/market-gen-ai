"""Tests for Automatic Business Analysis after Campaign Brief submission."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config.settings import get_settings
from app.database.db import init_db
from app.main import create_app
from app.models.schemas import BusinessGoalInput
from app.services.business_analyzer import analyze_campaign_brief


def _make_brief(**overrides: object) -> BusinessGoalInput:
    base: dict[str, object] = {
        "business_name": "Hari T-Shirt Store",
        "industry": "Fashion & Apparel",
        "product_or_offer": "Men's T-shirts, printed T-shirts, casual wear and combo offers",
        "location": "Coimbatore, Tamil Nadu",
        "target_audience": "College students and working professionals",
        "campaign_goal": "200 customer enquiries within 30 days",
        "campaign_duration_days": 30,
        "total_budget": 10000.0,
        "target_registrations": 200,
        "primary_conversion": "Customer enquiry via WhatsApp or form",
        "secondary_conversion": "Profile visit",
        "brand_tone": "Friendly, stylish, clear",
        "approved_claims": ["Combo offers available"],
        "prohibited_claims": ["Guaranteed lowest price everywhere"],
        "human_approval_decision": "PENDING",
    }
    base.update(overrides)
    return BusinessGoalInput(**base)


@pytest.fixture()
def api_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_file = tmp_path / "analysis_test.db"
    chroma_dir = tmp_path / "analysis_chroma"
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    monkeypatch.setenv("CHROMA_PERSIST_DIR", str(chroma_dir))
    monkeypatch.setenv("LLM_MODE", "offline")

    get_settings.cache_clear()
    init_db(db_file)
    app = create_app()

    with TestClient(app) as client:
        yield client

    get_settings.cache_clear()


def test_automatic_analysis_hari_tshirt_store(api_client: TestClient) -> None:
    payload = _make_brief().model_dump()
    resp = api_client.post("/api/v1/business-profile/analyze", json=payload)
    assert resp.status_code == 200

    body = resp.json()
    # Honest rule-based fallback label in offline mode
    assert body["analysis_source"] == "RULE_BASED_FALLBACK"
    assert "fallback" in body["analysis_source_label"].lower()

    # 1. Business Overview
    assert body["business_overview"]["business_name"] == "Hari T-Shirt Store"
    assert body["business_overview"]["location"] == "Coimbatore, Tamil Nadu"

    # 4. Budget Analysis calculations
    budget = body["budget_analysis"]
    assert budget["daily_budget"] == pytest.approx(333.33, abs=0.01)
    assert budget["cost_per_target_conversion"] == pytest.approx(50.0, abs=0.01)
    assert sum(c["share_pct"] for c in budget["channel_split"]) == pytest.approx(100.0)
    assert sum(c["amount_inr"] for c in budget["channel_split"]) == pytest.approx(10000.0)
    assert any("Instagram" in c["channel"] for c in budget["channel_split"])

    # 5. Goal Analysis calculations
    goal = body["campaign_goal_analysis"]
    assert goal["required_conversions_per_day"] == pytest.approx(6.67, abs=0.01)

    # 6. Problems & 7. Recommendations
    assert len(body["identified_problems"]) >= 1
    assert len(body["recommendations"]) == 6
    assert all(len(r["why"]) > 15 for r in body["recommendations"])

    # 3. Market analysis never invents fake competitors
    assert body["market_analysis"]["potential_competitors"] == []

    # 8. Analytics integration never fabricates pre-launch metrics
    handoff = body["analytics_handoff"]
    assert handoff["performance_data_available"] is False
    assert "audience_reach_pct" in handoff["missing_performance_metrics"]
    assert "ctr_pct" in handoff["missing_performance_metrics"]


def test_different_industries_produce_distinct_strategies(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_MODE", "offline")
    get_settings.cache_clear()

    saas_brief = _make_brief(
        business_name="CloudSync SaaS",
        industry="B2B Software / SaaS",
        product_or_offer="Automated workflow platform with free 14-day trial",
        location="Bengaluru, Karnataka",
        target_audience="Operations managers and founders at SMBs aged 28–45",
        campaign_goal="60 demo bookings in 30 days",
        total_budget=30000.0,
        target_registrations=60,
    )
    analysis = analyze_campaign_brief(saas_brief)
    assert analysis.business_overview.business_name == "CloudSync SaaS"
    assert "Hari T-Shirt Store" not in str(analysis.model_dump())
    assert any("LinkedIn" in c.channel for c in analysis.budget_analysis.channel_split)
    assert analysis.budget_analysis.daily_budget == 1000.0
    assert analysis.budget_analysis.cost_per_target_conversion == 500.0
    assert analysis.budget_analysis.assessment_status == "REASONABLE"


def test_broad_audience_and_unclear_location_detection(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_MODE", "offline")
    get_settings.cache_clear()

    broad_brief = _make_brief(
        business_name="Local Bakery",
        industry="Food & Bakery",
        product_or_offer="Cakes",
        location="India",
        target_audience="everyone",
        campaign_duration_days=7,
        total_budget=2000.0,
        target_registrations=100,
    )
    analysis = analyze_campaign_brief(broad_brief)
    assert analysis.target_audience_analysis.clarity_status == "TOO_BROAD"
    assert analysis.target_audience_analysis.is_clearly_defined is False
    problem_codes = {p.code for p in analysis.identified_problems}
    assert "BROAD_AUDIENCE" in problem_codes
    assert "UNCLEAR_LOCATION" in problem_codes
    assert "SHORT_DURATION" in problem_codes
    assert "TIGHT_BUDGET" in problem_codes
    assert "AGGRESSIVE_GOAL" in problem_codes


def test_missing_and_invalid_inputs_rejected(api_client: TestClient) -> None:
    # Missing required fields
    empty_resp = api_client.post("/api/v1/business-profile/analyze", json={})
    assert empty_resp.status_code == 422

    # Invalid negative budget
    bad_budget = _make_brief().model_dump()
    bad_budget["total_budget"] = -500.0
    budget_resp = api_client.post("/api/v1/business-profile/analyze", json=bad_budget)
    assert budget_resp.status_code == 422

    # Invalid duration 0
    bad_duration = _make_brief().model_dump()
    bad_duration["campaign_duration_days"] = 0
    dur_resp = api_client.post("/api/v1/business-profile/analyze", json=bad_duration)
    assert dur_resp.status_code == 422


@pytest.mark.parametrize("budget", [0.0, 1.0, 10000.0, 12000.0, 12001.0, 15000.0, 1000000.0])
def test_budget_boundary_values_accepted_exactly(api_client: TestClient, budget: float) -> None:
    payload = _make_brief(total_budget=budget).model_dump()
    resp = api_client.post("/api/v1/business-profile/analyze", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["budget_analysis"]["total_budget"] == pytest.approx(budget, abs=0.01)
    assert sum(c["amount_inr"] for c in body["budget_analysis"]["channel_split"]) == pytest.approx(
        budget, abs=0.01
    )


@pytest.mark.parametrize("invalid_budget", [-1.0, -500.0, -12000.0])
def test_budget_below_minimum_rejected(api_client: TestClient, invalid_budget: float) -> None:
    payload = _make_brief().model_dump()
    payload["total_budget"] = invalid_budget
    resp = api_client.post("/api/v1/business-profile/analyze", json=payload)
    assert resp.status_code == 422
