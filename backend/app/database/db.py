"""SQLite persistence layer for MarketMind AI workflow runs and six-agent outputs."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config.settings import get_settings

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Create a SQLite connection with WAL mode, busy timeout, and foreign keys enabled."""
    target_path = db_path or get_settings().database_path
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


def init_db(db_path: Path | None = None) -> Path:
    """Initialize SQLite tables from schema.sql and run idempotent column migrations."""
    target_path = db_path or get_settings().database_path
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection(target_path) as conn:
        conn.executescript(schema_sql)
        # Idempotent migration for existing databases created before analysis/analytics persistence
        existing_cols = {
            str(row["name"])
            for row in conn.execute("PRAGMA table_info(campaign_briefs)").fetchall()
        }
        if "analysis_json" not in existing_cols:
            conn.execute("ALTER TABLE campaign_briefs ADD COLUMN analysis_json TEXT")
        if "analytics_json" not in existing_cols:
            conn.execute("ALTER TABLE campaign_briefs ADD COLUMN analytics_json TEXT")
        conn.commit()
    return target_path


def _resolve_agent_status(
    agent_name: str,
    trace_status_by_stage: dict[str, str],
    output: dict[str, Any],
    *,
    is_execution_agent: bool = False,
    campaign_status: str = "PENDING",
) -> str:
    """Resolve persisted agent status from the actual execution_trace rather than hardcoding COMPLETED."""
    trace_status = trace_status_by_stage.get(agent_name)
    if trace_status is not None:
        if trace_status == "FAILED":
            return "FAILED"
        if is_execution_agent and trace_status == "COMPLETED":
            return campaign_status or "COMPLETED"
        return trace_status

    if is_execution_agent:
        return campaign_status or "SKIPPED"
    return "COMPLETED" if output else "SKIPPED"


def save_workflow_run(
    run_id: str,
    state: dict[str, Any],
    db_path: Path | None = None,
) -> None:
    """Persist a completed or checkpointed workflow run and its agent outputs."""
    target_path = init_db(db_path)
    created_at = datetime.now(timezone.utc).isoformat()

    trace_status_by_stage: dict[str, str] = {}
    for entry in state.get("execution_trace") or []:
        stage = entry.get("stage")
        status = entry.get("status")
        if stage and status:
            trace_status_by_stage[str(stage)] = str(status)

    campaign_status = str(state.get("campaign_status", "PENDING"))

    research_out = state.get("research_output") or {}
    customer_out = state.get("customer_output") or {}
    strategy_out = state.get("strategy_output") or {}
    content_out = state.get("content_output") or {}
    execution_out = state.get("execution_output") or {}
    analytics_out = state.get("analytics_output") or {}

    agent_records: list[tuple[int, str, str, str, dict[str, Any]]] = [
        (
            1,
            "market_research_agent",
            "Market Research Agent",
            _resolve_agent_status("Market Research Agent", trace_status_by_stage, research_out),
            research_out,
        ),
        (
            2,
            "customer_intelligence_agent",
            "Customer Intelligence Agent",
            _resolve_agent_status("Customer Intelligence Agent", trace_status_by_stage, customer_out),
            customer_out,
        ),
        (
            3,
            "marketing_strategy_agent",
            "Marketing Strategy Agent",
            _resolve_agent_status("Marketing Strategy Agent", trace_status_by_stage, strategy_out),
            strategy_out,
        ),
        (
            4,
            "creative_content_agent",
            "Creative Content Agent",
            _resolve_agent_status("Creative Content Agent", trace_status_by_stage, content_out),
            content_out,
        ),
        (
            5,
            "campaign_execution_agent",
            "Campaign Execution Agent",
            _resolve_agent_status(
                "Campaign Execution Agent",
                trace_status_by_stage,
                execution_out,
                is_execution_agent=True,
                campaign_status=campaign_status,
            ),
            execution_out,
        ),
        (
            6,
            "analytics_optimization_agent",
            "Analytics & Optimization Agent",
            _resolve_agent_status("Analytics & Optimization Agent", trace_status_by_stage, analytics_out),
            analytics_out,
        ),
    ]

    with get_connection(target_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO workflow_runs (
                run_id, created_at, business_name, campaign_goal, total_budget,
                campaign_duration_days, approval_status, workflow_status, data_status,
                state_json, final_report_json, errors_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                created_at,
                str(state.get("business_name", "")),
                str(state.get("campaign_goal", "")),
                float(state.get("total_budget", 0.0)),
                int(state.get("campaign_duration_days", 0)),
                str(state.get("approval_status", "PENDING")),
                str(state.get("workflow_status", "UNKNOWN")),
                "SIMULATED",
                json.dumps(state, default=str),
                json.dumps(state.get("final_report") or {}, default=str),
                json.dumps(state.get("errors") or [], default=str),
            ),
        )
        conn.execute("DELETE FROM agent_outputs WHERE run_id = ?", (run_id,))
        for order, agent_id, agent_name, status, output in agent_records:
            conn.execute(
                """
                INSERT INTO agent_outputs (
                    run_id, agent_order, agent_id, agent_name, status, output_json, executed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    order,
                    agent_id,
                    agent_name,
                    status,
                    json.dumps(output, default=str),
                    created_at,
                ),
            )
        conn.commit()


def list_workflow_runs(limit: int = 20, db_path: Path | None = None) -> list[dict[str, Any]]:
    """Return recent saved workflow runs ordered newest first."""
    target_path = init_db(db_path)
    with get_connection(target_path) as conn:
        rows = conn.execute(
            """
            SELECT run_id, created_at, business_name, campaign_goal, total_budget,
                   campaign_duration_days, approval_status, workflow_status, data_status
            FROM workflow_runs
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_workflow_run(run_id: str, db_path: Path | None = None) -> dict[str, Any] | None:
    """Retrieve a single workflow run with parsed JSON state."""
    target_path = init_db(db_path)
    with get_connection(target_path) as conn:
        row = conn.execute(
            "SELECT * FROM workflow_runs WHERE run_id = ?",
            (run_id,),
        ).fetchone()
    if row is None:
        return None
    record = dict(row)
    record["state"] = json.loads(record["state_json"])
    record["final_report"] = json.loads(record["final_report_json"])
    record["errors"] = json.loads(record["errors_json"])
    return record


def list_agent_outputs(run_id: str, db_path: Path | None = None) -> list[dict[str, Any]]:
    """Retrieve all persisted agent outputs for a given run_id."""
    target_path = init_db(db_path)
    with get_connection(target_path) as conn:
        rows = conn.execute(
            """
            SELECT agent_order, agent_id, agent_name, status, output_json, executed_at
            FROM agent_outputs
            WHERE run_id = ?
            ORDER BY agent_order ASC
            """,
            (run_id,),
        ).fetchall()
    results: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        item["output"] = json.loads(item["output_json"])
        results.append(item)
    return results


def _row_to_brief_dict(row: sqlite3.Row) -> dict[str, Any]:
    raw_analysis = row["analysis_json"] if "analysis_json" in row.keys() else None
    raw_analytics = row["analytics_json"] if "analytics_json" in row.keys() else None
    return {
        "brief_id": str(row["brief_id"]),
        "created_at": str(row["created_at"]),
        "updated_at": str(row["updated_at"]),
        "business_name": str(row["business_name"]),
        "industry": str(row["industry"]),
        "location": str(row["location"]),
        "product_or_offer": str(row["product_or_offer"]),
        "target_audience": str(row["target_audience"]),
        "campaign_goal": str(row["campaign_goal"]),
        "total_budget": float(row["total_budget"]),
        "campaign_duration_days": int(row["campaign_duration_days"]),
        "target_registrations": int(row["target_registrations"]),
        "primary_conversion": str(row["primary_conversion"]),
        "secondary_conversion": str(row["secondary_conversion"]),
        "brand_tone": str(row["brand_tone"]),
        "approved_claims": json.loads(row["approved_claims_json"]),
        "prohibited_claims": json.loads(row["prohibited_claims_json"]),
        "human_approval_decision": str(row["human_approval_decision"]),
        "analysis": json.loads(raw_analysis) if raw_analysis else None,
        "analytics": json.loads(raw_analytics) if raw_analytics else None,
    }


def save_campaign_brief(
    payload: dict[str, Any],
    brief_id: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Insert a new Campaign Brief record (or update if brief_id exists), preserving analysis & analytics."""
    target_path = init_db(db_path)
    now_iso = datetime.now(timezone.utc).isoformat()
    resolved_id = brief_id or f"brief_{uuid.uuid4().hex[:12]}"

    with get_connection(target_path) as conn:
        existing = conn.execute(
            "SELECT created_at, analysis_json, analytics_json FROM campaign_briefs WHERE brief_id = ?",
            (resolved_id,),
        ).fetchone()
        created_at = str(existing["created_at"]) if existing is not None else now_iso
        existing_analysis = existing["analysis_json"] if existing is not None else None
        existing_analytics = existing["analytics_json"] if existing is not None else None
        conn.execute(
            """
            INSERT OR REPLACE INTO campaign_briefs (
                brief_id, created_at, updated_at,
                business_name, industry, location, product_or_offer,
                target_audience, campaign_goal, total_budget,
                campaign_duration_days, target_registrations,
                primary_conversion, secondary_conversion, brand_tone,
                approved_claims_json, prohibited_claims_json, human_approval_decision,
                analysis_json, analytics_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                resolved_id,
                created_at,
                now_iso,
                str(payload.get("business_name", "")),
                str(payload.get("industry", "")),
                str(payload.get("location", "")),
                str(payload.get("product_or_offer", "")),
                str(payload.get("target_audience", "")),
                str(payload.get("campaign_goal", "")),
                float(payload.get("total_budget", 0.0)),
                int(payload.get("campaign_duration_days", 30)),
                int(payload.get("target_registrations", 100)),
                str(payload.get("primary_conversion", "Completed sign-up or lead form")),
                str(payload.get("secondary_conversion", "General enquiry")),
                str(payload.get("brand_tone", "Professional, clear, helpful, honest")),
                json.dumps(list(payload.get("approved_claims") or [])),
                json.dumps(list(payload.get("prohibited_claims") or [])),
                str(payload.get("human_approval_decision", "PENDING")),
                existing_analysis,
                existing_analytics,
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM campaign_briefs WHERE brief_id = ?",
            (resolved_id,),
        ).fetchone()
    return _row_to_brief_dict(row)


def save_brief_analysis(
    brief_id: str,
    analysis: dict[str, Any],
    db_path: Path | None = None,
) -> bool:
    """Persist generated Business Analysis JSON on the specified campaign_briefs record."""
    target_path = init_db(db_path)
    now_iso = datetime.now(timezone.utc).isoformat()
    with get_connection(target_path) as conn:
        cursor = conn.execute(
            "UPDATE campaign_briefs SET analysis_json = ?, updated_at = ? WHERE brief_id = ?",
            (json.dumps(analysis, default=str), now_iso, brief_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def save_brief_analytics(
    brief_id: str,
    analytics: dict[str, Any],
    db_path: Path | None = None,
) -> bool:
    """Persist generated Low-Reach Analytics JSON on the specified campaign_briefs record."""
    target_path = init_db(db_path)
    now_iso = datetime.now(timezone.utc).isoformat()
    with get_connection(target_path) as conn:
        cursor = conn.execute(
            "UPDATE campaign_briefs SET analytics_json = ?, updated_at = ? WHERE brief_id = ?",
            (json.dumps(analytics, default=str), now_iso, brief_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def get_latest_brief_analysis(db_path: Path | None = None) -> dict[str, Any] | None:
    """Return the most recently persisted Business Analysis from SQLite."""
    target_path = init_db(db_path)
    with get_connection(target_path) as conn:
        row = conn.execute(
            "SELECT analysis_json FROM campaign_briefs WHERE analysis_json IS NOT NULL ORDER BY updated_at DESC LIMIT 1"
        ).fetchone()
    return json.loads(row["analysis_json"]) if row is not None and row["analysis_json"] else None


def get_latest_brief_analytics(db_path: Path | None = None) -> dict[str, Any] | None:
    """Return the most recently persisted Low-Reach Analytics from SQLite."""
    target_path = init_db(db_path)
    with get_connection(target_path) as conn:
        row = conn.execute(
            "SELECT analytics_json FROM campaign_briefs WHERE analytics_json IS NOT NULL ORDER BY updated_at DESC LIMIT 1"
        ).fetchone()
    return json.loads(row["analytics_json"]) if row is not None and row["analytics_json"] else None


def normalize_email(email: str) -> str:
    """Normalize email address before deduplication checks."""
    return email.strip().lower()


def _row_to_registration_dict(row: sqlite3.Row) -> dict[str, Any]:
    consent = bool(row["email_consent"])
    return {
        "registration_id": str(row["registration_id"]),
        "created_at": str(row["created_at"]),
        "full_name": str(row["full_name"]),
        "email": str(row["email"]),
        "email_normalized": str(row["email_normalized"]),
        "audience_segment": str(row["audience_segment"]),
        "offer_interest": str(row["offer_interest"]),
        "email_consent": consent,
        "marketing_emails_allowed": bool(row["marketing_emails_allowed"]),
        "city": str(row["city"]) if row["city"] is not None else None,
        "utm_source": str(row["utm_source"]) if row["utm_source"] is not None else None,
    }


def register_customer(
    payload: dict[str, Any],
    db_path: Path | None = None,
) -> tuple[dict[str, Any], bool]:
    """Persist a unique customer registration respecting email consent and deduplication.

    Returns (record_dict, is_new). Duplicate normalized emails return (existing_record, False)
    and are never counted as new conversions.
    """
    target_path = init_db(db_path)
    email_raw = str(payload.get("email", "")).strip()
    email_norm = normalize_email(email_raw)
    consent = bool(payload.get("email_consent", False))
    city = str(payload["city"]).strip() if payload.get("city") else None
    utm_source = str(payload["utm_source"]).strip() if payload.get("utm_source") else None

    with get_connection(target_path) as conn:
        existing = conn.execute(
            "SELECT * FROM campaign_registrations WHERE email_normalized = ?",
            (email_norm,),
        ).fetchone()
        if existing is not None:
            return _row_to_registration_dict(existing), False

        reg_id = f"reg_{uuid.uuid4().hex[:12]}"
        created_at = datetime.now(timezone.utc).isoformat()
        conn.execute(
            """
            INSERT INTO campaign_registrations (
                registration_id, created_at, full_name, email, email_normalized,
                audience_segment, offer_interest, email_consent,
                marketing_emails_allowed, city, utm_source, is_simulated
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                reg_id,
                created_at,
                str(payload.get("full_name", "")).strip(),
                email_raw,
                email_norm,
                str(payload.get("audience_segment", "")).strip(),
                str(payload.get("offer_interest", "")).strip(),
                1 if consent else 0,
                1 if consent else 0,
                city or None,
                utm_source or None,
                1,
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM campaign_registrations WHERE registration_id = ?",
            (reg_id,),
        ).fetchone()
    return _row_to_registration_dict(row), True


def list_registrations(db_path: Path | None = None) -> list[dict[str, Any]]:
    """List all unique saved customer registrations newest first."""
    target_path = init_db(db_path)
    with get_connection(target_path) as conn:
        rows = conn.execute(
            "SELECT * FROM campaign_registrations ORDER BY created_at DESC"
        ).fetchall()
    return [_row_to_registration_dict(row) for row in rows]


def get_latest_campaign_brief(db_path: Path | None = None) -> dict[str, Any] | None:
    """Return the most recently updated saved Campaign Brief from SQLite."""
    target_path = init_db(db_path)
    with get_connection(target_path) as conn:
        row = conn.execute(
            "SELECT * FROM campaign_briefs ORDER BY updated_at DESC LIMIT 1"
        ).fetchone()
    return _row_to_brief_dict(row) if row is not None else None


def get_campaign_brief(brief_id: str, db_path: Path | None = None) -> dict[str, Any] | None:
    """Return a specific saved Campaign Brief by brief_id."""
    target_path = init_db(db_path)
    with get_connection(target_path) as conn:
        row = conn.execute(
            "SELECT * FROM campaign_briefs WHERE brief_id = ?",
            (brief_id,),
        ).fetchone()
    return _row_to_brief_dict(row) if row is not None else None


def update_campaign_brief(
    brief_id: str,
    payload: dict[str, Any],
    db_path: Path | None = None,
) -> dict[str, Any] | None:
    """Update an existing Campaign Brief record by brief_id; return None if not found."""
    target_path = init_db(db_path)
    with get_connection(target_path) as conn:
        existing = conn.execute(
            "SELECT brief_id FROM campaign_briefs WHERE brief_id = ?",
            (brief_id,),
        ).fetchone()
    if existing is None:
        return None
    return save_campaign_brief(payload, brief_id=brief_id, db_path=target_path)
