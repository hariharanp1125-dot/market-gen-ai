"""Tests for Customer Registration, Email Consent Validation, and Email Deduplication."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config.settings import get_settings
from app.database.db import init_db
from app.main import create_app


@pytest.fixture()
def api_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_file = tmp_path / "consent_test.db"
    chroma_dir = tmp_path / "consent_chroma"
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    monkeypatch.setenv("CHROMA_PERSIST_DIR", str(chroma_dir))
    monkeypatch.setenv("LLM_MODE", "offline")
    get_settings.cache_clear()
    init_db(db_file)
    app = create_app()
    with TestClient(app) as client:
        yield client
    get_settings.cache_clear()


def test_registration_without_consent_is_allowed_and_counted(api_client: TestClient) -> None:
    payload = {
        "full_name": "Demo Student One",
        "email": "student1@example.test",
        "audience_segment": "College students",
        "offer_interest": "Printed T-shirts combo",
        "email_consent": False,
        "utm_source": "instagram_reels",
    }
    resp = api_client.post("/api/v1/workflows/registrations", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["email_consent"] is False
    assert body["marketing_emails_allowed"] is False
    assert body["is_duplicate"] is False
    assert body["counted_as_conversion"] is True
    assert body["city"] is None
    assert body["utm_source"] == "instagram_reels"
    assert "do not send marketing emails" in body["email_action"].lower()
    assert "simulation" in body["simulation_disclosure"].lower()


def test_registration_with_consent_allows_marketing_emails(api_client: TestClient) -> None:
    payload = {
        "full_name": "Demo Professional",
        "email": "pro@example.test",
        "audience_segment": "Working professionals",
        "offer_interest": "Casual wear",
        "email_consent": True,
        "city": "Coimbatore",
        "utm_source": "facebook_local",
    }
    resp = api_client.post("/api/v1/workflows/registrations", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["email_consent"] is True
    assert body["marketing_emails_allowed"] is True
    assert body["is_duplicate"] is False
    assert body["counted_as_conversion"] is True
    assert body["city"] == "Coimbatore"
    assert body["utm_source"] == "facebook_local"
    assert "permitted" in body["email_action"].lower()


def test_default_consent_is_false_when_omitted(api_client: TestClient) -> None:
    payload = {
        "full_name": "Demo Default",
        "email": "default@example.test",
        "audience_segment": "College students",
        "offer_interest": "Men's T-shirts",
    }
    resp = api_client.post("/api/v1/workflows/registrations", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["email_consent"] is False
    assert body["marketing_emails_allowed"] is False
    assert body["counted_as_conversion"] is True

    listing = api_client.get("/api/v1/workflows/registrations").json()
    assert listing["signup_form_rules"]["email_consent_default"] is False
    assert listing["signup_form_rules"]["email_requires_consent"] is True
    assert listing["signup_form_rules"]["real_personal_data_used"] is False
    assert listing["signup_form_rules"]["simulation_disclosure_required"] is True


def test_invalid_email_and_missing_required_fields_rejected(api_client: TestClient) -> None:
    # Invalid email
    bad_email = {
        "full_name": "Demo User",
        "email": "not-an-email",
        "audience_segment": "College students",
        "offer_interest": "Combo offers",
        "email_consent": False,
    }
    assert api_client.post("/api/v1/workflows/registrations", json=bad_email).status_code == 422

    # Whitespace-only full name
    empty_name = {**bad_email, "full_name": "   ", "email": "valid@example.test"}
    assert api_client.post("/api/v1/workflows/registrations", json=empty_name).status_code == 422

    # Missing required fields
    missing_fields = {"full_name": "Only Name", "email": "only@example.test"}
    assert api_client.post("/api/v1/workflows/registrations", json=missing_fields).status_code == 422


def test_duplicate_email_normalized_and_not_double_counted(api_client: TestClient) -> None:
    first = api_client.post(
        "/api/v1/workflows/registrations",
        json={
            "full_name": "First Entry",
            "email": "Hari.Demo@Example.Test",
            "audience_segment": "College students",
            "offer_interest": "Printed T-shirts",
            "email_consent": False,
            "utm_source": "instagram",
        },
    ).json()
    assert first["is_duplicate"] is False
    assert first["counted_as_conversion"] is True
    assert first["email_normalized"] == "hari.demo@example.test"

    # Duplicate submission with different case & surrounding spaces
    dup = api_client.post(
        "/api/v1/workflows/registrations",
        json={
            "full_name": "Duplicate Entry",
            "email": "  hari.demo@example.test  ",
            "audience_segment": "Working professionals",
            "offer_interest": "Casual wear",
            "email_consent": True,
        },
    ).json()
    assert dup["is_duplicate"] is True
    assert dup["counted_as_conversion"] is False
    assert dup["registration_id"] == first["registration_id"]

    # Register one more unique consented user
    api_client.post(
        "/api/v1/workflows/registrations",
        json={
            "full_name": "Second Unique",
            "email": "second@example.test",
            "audience_segment": "Working professionals",
            "offer_interest": "Combo offers",
            "email_consent": True,
        },
    )

    listing = api_client.get("/api/v1/workflows/registrations").json()
    assert listing["total_registrations"] == 2
    assert listing["consented_count"] == 1
    assert listing["non_consented_count"] == 1
