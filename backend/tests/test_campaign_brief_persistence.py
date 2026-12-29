"""Tests for Campaign Brief SQLite persistence across navigation, refreshes, and restarts."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config.settings import get_settings
from app.database.db import init_db
from app.main import create_app


def _sample_brief(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "business_name": "Hari T-Shirt Store",
        "industry": "Fashion & Apparel",
        "location": "Coimbatore, Tamil Nadu",
        "product_or_offer": "Men's T-shirts, printed T-shirts, casual wear and combo offers",
        "target_audience": "College students and working professionals",
        "campaign_goal": "200 customer enquiries within 30 days",
        "total_budget": 12000.0,
        "campaign_duration_days": 30,
        "target_registrations": 200,
        "primary_conversion": "Customer enquiry via WhatsApp",
        "secondary_conversion": "Profile visit",
        "brand_tone": "Friendly, stylish, honest",
        "approved_claims": ["Combo offers available"],
        "prohibited_claims": ["Guaranteed lowest price"],
        "human_approval_decision": "PENDING",
    }
    payload.update(overrides)
    return payload


@pytest.fixture()
def db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "brief_persistence_test.db"
    chroma_dir = tmp_path / "brief_persistence_chroma"
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    monkeypatch.setenv("CHROMA_PERSIST_DIR", str(chroma_dir))
    monkeypatch.setenv("LLM_MODE", "offline")
    get_settings.cache_clear()
    init_db(db_file)
    yield db_file
    get_settings.cache_clear()


def test_save_retrieve_and_update_campaign_brief(db_path: Path) -> None:
    with TestClient(create_app()) as client:
        # Initially no saved brief
        assert client.get("/api/v1/business-profile/brief/latest").json() is None

        # Save brief with exact budget ₹12,000
        create_resp = client.post("/api/v1/business-profile/brief", json=_sample_brief())
        assert create_resp.status_code == 201
        created = create_resp.json()
        brief_id = created["brief_id"]
        assert created["business_name"] == "Hari T-Shirt Store"
        assert created["total_budget"] == 12000.0
        assert created["campaign_duration_days"] == 30
        assert created["target_registrations"] == 200

        # Retrieve latest (simulates returning from Analytics / browser refresh)
        latest_resp = client.get("/api/v1/business-profile/brief/latest")
        assert latest_resp.status_code == 200
        latest = latest_resp.json()
        assert latest["brief_id"] == brief_id
        assert latest["total_budget"] == 12000.0
        assert latest["location"] == "Coimbatore, Tamil Nadu"

        # Update existing brief record in-place
        updated_payload = _sample_brief(
            product_or_offer="Printed T-shirts & weekend combo packs",
            total_budget=12000.0,
            target_registrations=240,
        )
        update_resp = client.put(f"/api/v1/business-profile/brief/{brief_id}", json=updated_payload)
        assert update_resp.status_code == 200
        updated = update_resp.json()
        assert updated["brief_id"] == brief_id
        assert updated["product_or_offer"] == "Printed T-shirts & weekend combo packs"
        assert updated["total_budget"] == 12000.0
        assert updated["target_registrations"] == 240

    # Simulate closing and reopening the application (brand-new FastAPI app pointing at same SQLite DB)
    get_settings.cache_clear()
    with TestClient(create_app()) as reopened_client:
        after_restart = reopened_client.get("/api/v1/business-profile/brief/latest").json()
        assert after_restart is not None
        assert after_restart["brief_id"] == brief_id
        assert after_restart["product_or_offer"] == "Printed T-shirts & weekend combo packs"
        assert after_restart["total_budget"] == 12000.0
        assert after_restart["target_registrations"] == 240


def test_multiple_briefs_remain_isolated(db_path: Path) -> None:
    with TestClient(create_app()) as client:
        first = client.post(
            "/api/v1/business-profile/brief",
            json=_sample_brief(business_name="Hari T-Shirt Store", total_budget=12000.0),
        ).json()
        second = client.post(
            "/api/v1/business-profile/brief",
            json=_sample_brief(business_name="CloudSync SaaS", industry="SaaS", total_budget=30000.0),
        ).json()

        assert first["brief_id"] != second["brief_id"]
        # Fetch first explicitly by ID: unchanged
        fetched_first = client.get(f"/api/v1/business-profile/brief/{first['brief_id']}").json()
        assert fetched_first["business_name"] == "Hari T-Shirt Store"
        assert fetched_first["total_budget"] == 12000.0
        # Latest is second
        fetched_latest = client.get("/api/v1/business-profile/brief/latest").json()
        assert fetched_latest["brief_id"] == second["brief_id"]
        # Unknown ID returns 404
        assert client.get("/api/v1/business-profile/brief/brief_unknown").status_code == 404


def test_empty_and_invalid_briefs_cannot_overwrite_saved_data(db_path: Path) -> None:
    with TestClient(create_app()) as client:
        # Empty brief rejected on create
        empty_payload = {
            "business_name": "",
            "industry": "",
            "location": "",
            "product_or_offer": "",
            "target_audience": "",
            "campaign_goal": "",
            "total_budget": 0.0,
        }
        assert client.post("/api/v1/business-profile/brief", json=empty_payload).status_code == 422

        # Save valid brief
        saved = client.post("/api/v1/business-profile/brief", json=_sample_brief()).json()
        brief_id = saved["brief_id"]

        # Empty update rejected — saved record preserved!
        assert client.put(f"/api/v1/business-profile/brief/{brief_id}", json=empty_payload).status_code == 422
        still_there = client.get(f"/api/v1/business-profile/brief/{brief_id}").json()
        assert still_there["business_name"] == "Hari T-Shirt Store"
        assert still_there["total_budget"] == 12000.0

        # Negative budget rejected
        bad_budget = _sample_brief(total_budget=-100.0)
        assert client.put(f"/api/v1/business-profile/brief/{brief_id}", json=bad_budget).status_code == 422


def test_full_brief_analysis_and_analytics_persist_across_restart_and_campaigns(db_path: Path) -> None:
    with TestClient(create_app()) as client:
        # Campaign 1: Hari T-Shirt Store
        c1 = client.post(
            "/api/v1/business-profile/brief",
            json=_sample_brief(business_name="Hari T-Shirt Store", total_budget=12000.0),
        ).json()
        c1_id = c1["brief_id"]

        # Persist Business Analysis for Campaign 1
        a1_resp = client.post(
            f"/api/v1/business-profile/analyze?brief_id={c1_id}",
            json=_sample_brief(business_name="Hari T-Shirt Store", total_budget=12000.0),
        )
        assert a1_resp.status_code == 200
        a1 = a1_resp.json()
        assert a1["budget_analysis"]["total_budget"] == 12000.0

        # Persist Analytics for Campaign 1 with custom metrics
        custom_analytics_payload = {
            "business_name": "Hari T-Shirt Store",
            "industry": "Fashion & Apparel",
            "location": "Coimbatore, Tamil Nadu",
            "products": "Men's T-shirts and combo offers",
            "target_audience": "College students and working professionals",
            "campaign_duration_days": 30,
            "total_target_audience_count": 10000,
            "unique_audience_reached": 4200,
            "target_reach_pct": 80.0,
            "impressions": 14000,
            "target_impressions": 25000,
            "clicks": 420,
            "target_clicks": 1000,
            "target_ctr_pct": 4.0,
            "customer_enquiries": 65,
            "target_enquiries": 200,
            "budget_spent": 4500.0,
            "total_budget": 12000.0,
            "instagram_budget_share_pct": 60.0,
            "facebook_budget_share_pct": 40.0,
            "use_llm": False,
        }
        an1_resp = client.post(
            f"/api/v1/workflows/analytics/low-reach-optimize?brief_id={c1_id}",
            json=custom_analytics_payload,
        )
        assert an1_resp.status_code == 200
        assert an1_resp.json()["metrics"]["audience_reach_pct"] == 42.0
        assert an1_resp.json()["metrics"]["ctr_pct"] == 3.0

        # Editing Campaign 1 brief MUST preserve linked analysis & analytics
        edited = client.put(
            f"/api/v1/business-profile/brief/{c1_id}",
            json=_sample_brief(
                business_name="Hari T-Shirt Store",
                total_budget=12000.0,
                brand_tone="Bold, friendly, clear",
            ),
        ).json()
        assert edited["analysis"] is not None
        assert edited["analysis"]["budget_analysis"]["total_budget"] == 12000.0
        assert edited["analytics"] is not None
        assert edited["analytics"]["metrics"]["audience_reach_pct"] == 42.0

        # Create Campaign 2 — must NOT overwrite Campaign 1's data
        c2 = client.post(
            "/api/v1/business-profile/brief",
            json=_sample_brief(
                business_name="CloudSync SaaS",
                industry="B2B Software / SaaS",
                total_budget=30000.0,
            ),
        ).json()
        c2_id = c2["brief_id"]
        assert c2_id != c1_id
        c2_analysis = client.post(
            f"/api/v1/business-profile/analyze?brief_id={c2_id}",
            json=_sample_brief(
                business_name="CloudSync SaaS",
                industry="B2B Software / SaaS",
                total_budget=30000.0,
            ),
        ).json()
        assert c2_analysis["business_overview"]["business_name"] == "CloudSync SaaS"

    # Restart app: verify BOTH campaigns are intact & isolated, and latest analytics returns Campaign 1's saved run
    get_settings.cache_clear()
    with TestClient(create_app()) as restarted:
        c1_after = restarted.get(f"/api/v1/business-profile/brief/{c1_id}").json()
        assert c1_after["business_name"] == "Hari T-Shirt Store"
        assert c1_after["total_budget"] == 12000.0
        assert c1_after["analysis"]["business_overview"]["business_name"] == "Hari T-Shirt Store"
        assert c1_after["analytics"]["metrics"]["unique_audience_reached"] == 4200

        c2_after = restarted.get(f"/api/v1/business-profile/brief/{c2_id}").json()
        assert c2_after["business_name"] == "CloudSync SaaS"
        assert c2_after["total_budget"] == 30000.0
        assert c2_after["analysis"]["business_overview"]["business_name"] == "CloudSync SaaS"
        assert c2_after["analytics"] is None

        latest_analytics = restarted.get("/api/v1/workflows/analytics/latest").json()
        assert latest_analytics["metrics"]["unique_audience_reached"] == 4200
        assert latest_analytics["data_status"] == "SIMULATED"

        latest_analysis = restarted.get("/api/v1/business-profile/analysis/latest").json()
        assert latest_analysis["business_overview"]["business_name"] == "CloudSync SaaS"
