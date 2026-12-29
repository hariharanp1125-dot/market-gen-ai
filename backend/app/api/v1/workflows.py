"""Workflow orchestration, Human Approval checkpoint, and analytics endpoints."""

from __future__ import annotations

import re
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.agents.analytics_optimizer_agent import (
    analyze_low_reach_and_optimize,
    separate_forecast_and_actual_rows,
)
from app.api.deps import get_app_settings
from app.config.settings import Settings
from app.data.demo_data import HARI_TSHIRT_LOW_REACH_SCENARIO
from app.database.db import (
    get_latest_brief_analytics,
    get_workflow_run,
    list_registrations,
    list_workflow_runs,
    register_customer,
    save_brief_analytics,
)
from app.models.schemas import (
    ApprovalActionRequest,
    BusinessGoalInput,
    CustomerRegistrationInput,
    CustomerRegistrationResponse,
    FinalMarketingReport,
    KpiSummaryItem,
    LowReachAnalyticsResponse,
    LowReachMetricsInput,
    RegistrationListResponse,
    WorkflowAnalyticsResponse,
    WorkflowRunDetailResponse,
    WorkflowRunListResponse,
    WorkflowRunSummary,
)
from app.orchestration.graph import resume_workflow_after_approval, run_marketing_workflow

router = APIRouter(prefix="/workflows", tags=["workflows"])


def _state_to_detail_response(run_id: str, state: dict[str, Any]) -> WorkflowRunDetailResponse:
    return WorkflowRunDetailResponse(
        run_id=run_id,
        business_name=str(state.get("business_name", "")),
        location=str(state.get("location", "")),
        campaign_goal=str(state.get("campaign_goal", "")),
        campaign_duration_days=int(state.get("campaign_duration_days", 30)),
        total_budget=float(state.get("total_budget", 0.0)),
        target_registrations=int(state.get("target_registrations", 200)),
        approval_status=state.get("approval_status", "PENDING"),
        workflow_status=str(state.get("workflow_status", "UNKNOWN")),
        campaign_status=str(state.get("campaign_status", "NOT_STARTED")),
        data_status="SIMULATED",
        execution_trace=list(state.get("execution_trace") or []),
        research_output=dict(state.get("research_output") or {}),
        customer_output=dict(state.get("customer_output") or {}),
        strategy_output=dict(state.get("strategy_output") or {}),
        content_output=dict(state.get("content_output") or {}),
        campaign_plan_output=dict(state.get("campaign_plan_output") or {}),
        brand_guard_output=dict(state.get("brand_guard_output") or {}),
        execution_output=dict(state.get("execution_output") or {}),
        analytics_output=dict(state.get("analytics_output") or {}),
        feedback_to_strategy=str(state.get("feedback_to_strategy") or ""),
        final_report=dict(state.get("final_report") or {}),
        errors=list(state.get("errors") or []),
    )


@router.post("/run", response_model=WorkflowRunDetailResponse, status_code=status.HTTP_201_CREATED)
def start_workflow(
    payload: BusinessGoalInput,
    settings: Settings = Depends(get_app_settings),
) -> WorkflowRunDetailResponse:
    """Start the six-agent LangGraph workflow and persist results to SQLite."""
    run_id, final_state = run_marketing_workflow(
        payload,
        persist=True,
        db_path=settings.database_path,
    )
    return _state_to_detail_response(run_id, final_state)


@router.get("", response_model=WorkflowRunListResponse)
def get_workflow_runs(
    limit: int = Query(default=20, ge=1, le=100),
    settings: Settings = Depends(get_app_settings),
) -> WorkflowRunListResponse:
    """List persisted workflow runs ordered newest first."""
    rows = list_workflow_runs(limit=limit, db_path=settings.database_path)
    summaries = [WorkflowRunSummary(**row) for row in rows]
    return WorkflowRunListResponse(runs=summaries, total=len(summaries))


_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_SIMULATION_DISCLOSURE = (
    "SIMULATION MODE: Demo registration form only. No real personal data is used and no automated marketing emails are sent."
)
_SIGNUP_FORM_RULES: dict[str, object] = {
    "required_fields": ["full_name", "email", "audience_segment", "offer_interest", "email_consent"],
    "optional_fields": ["city"],
    "auto_captured": ["utm_source"],
    "email_consent_default": False,
    "email_requires_consent": True,
    "deduplication_rule": "Count one registration per unique email address.",
    "real_personal_data_used": False,
    "simulation_disclosure_required": True,
}


def _build_registration_response(
    record: dict[str, Any],
    *,
    is_duplicate: bool,
) -> CustomerRegistrationResponse:
    consent = bool(record["email_consent"])
    email_action = (
        "No marketing emails will be sent (duplicate submission ignored)."
        if is_duplicate
        else "Marketing emails permitted according to consent (not sent in simulation mode)."
        if consent
        else "Do not send marketing emails (consent not granted)."
    )
    return CustomerRegistrationResponse(
        **record,
        is_duplicate=is_duplicate,
        counted_as_conversion=not is_duplicate,
        email_action=email_action,
        simulation_disclosure=_SIMULATION_DISCLOSURE,
    )


@router.post("/registrations", response_model=CustomerRegistrationResponse)
def submit_customer_registration(
    payload: CustomerRegistrationInput,
    settings: Settings = Depends(get_app_settings),
) -> CustomerRegistrationResponse:
    """Register a customer obeying Consent & Sign-Up Form Rules.

    Email marketing consent is optional for registration: customers with email_consent=False
    are registered and counted normally, while marketing emails remain strictly blocked.
    Duplicate normalized emails are not counted as new conversions.
    """
    full_name = payload.full_name.strip()
    email = payload.email.strip()
    audience_segment = payload.audience_segment.strip()
    offer_interest = payload.offer_interest.strip()

    if not full_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Full name must not be empty.",
        )
    if not _EMAIL_PATTERN.match(email):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Please enter a valid email address.",
        )
    if not audience_segment:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Audience segment is required.",
        )
    if not offer_interest:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Offer interest is required.",
        )

    record, is_new = register_customer(
        {
            "full_name": full_name,
            "email": email,
            "audience_segment": audience_segment,
            "offer_interest": offer_interest,
            "email_consent": bool(payload.email_consent),
            "city": payload.city,
            "utm_source": payload.utm_source,
        },
        db_path=settings.database_path,
    )
    return _build_registration_response(record, is_duplicate=not is_new)


@router.get("/registrations", response_model=RegistrationListResponse)
def get_customer_registrations(
    settings: Settings = Depends(get_app_settings),
) -> RegistrationListResponse:
    """List unique saved customer registrations with consent and conversion counts."""
    records = list_registrations(db_path=settings.database_path)
    responses = [_build_registration_response(r, is_duplicate=False) for r in records]
    consented = sum(1 for r in records if r["email_consent"])
    non_consented = len(records) - consented
    return RegistrationListResponse(
        registrations=responses,
        total_registrations=len(records),
        consented_count=consented,
        non_consented_count=non_consented,
        signup_form_rules=_SIGNUP_FORM_RULES,
        simulation_disclosure=_SIMULATION_DISCLOSURE,
    )


@router.get("/{run_id}", response_model=WorkflowRunDetailResponse)
def get_workflow_status(
    run_id: str,
    settings: Settings = Depends(get_app_settings),
) -> WorkflowRunDetailResponse:
    """Retrieve workflow status, execution trace, six agent outputs, and final report."""
    record = get_workflow_run(run_id, db_path=settings.database_path)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow run not found.")
    return _state_to_detail_response(run_id, record["state"])


@router.post("/{run_id}/approval", response_model=WorkflowRunDetailResponse)
def submit_human_approval(
    run_id: str,
    body: ApprovalActionRequest,
    settings: Settings = Depends(get_app_settings),
) -> WorkflowRunDetailResponse:
    """Submit Human Approval decision; PENDING, REJECTED, and REVISION_REQUESTED never execute campaigns."""
    updated_state = resume_workflow_after_approval(
        run_id,
        body.decision,
        feedback_note=body.feedback_note,
        persist=True,
        db_path=settings.database_path,
    )
    if updated_state is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow run not found.")
    return _state_to_detail_response(run_id, updated_state)


@router.get("/{run_id}/analytics", response_model=WorkflowAnalyticsResponse)
def get_workflow_analytics(
    run_id: str,
    data_status: Literal["SIMULATED", "REAL"] = Query(default="SIMULATED"),
    settings: Settings = Depends(get_app_settings),
) -> WorkflowAnalyticsResponse:
    """Return strictly separated Forecast (SIMULATED) or Verified Actual (REAL) analytics."""
    record = get_workflow_run(run_id, db_path=settings.database_path)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow run not found.")

    state = record["state"]
    execution_output = state.get("execution_output") or {}
    separated = separate_forecast_and_actual_rows(execution_output.get("simulated_rows") or [])
    forecast_count = len(separated["forecast_rows"])
    actual_count = len(separated["actual_rows"])
    duration = int(state.get("campaign_duration_days", 30))

    if data_status == "REAL":
        return WorkflowAnalyticsResponse(
            run_id=run_id,
            data_status="REAL",
            data_label="Verified Actuals",
            reporting_period=f"Verified Actuals (Day 1–{duration})",
            forecast_rows_count=forecast_count,
            actual_rows_count=actual_count,
            kpis=[],
            ab_test_assessment="No verified live A/B conversion records available yet.",
            optimization_recommendations=[],
            feedback_to_strategy="",
        )

    analytics_output = state.get("analytics_output") or {}
    if not analytics_output:
        return WorkflowAnalyticsResponse(
            run_id=run_id,
            data_status="SIMULATED",
            data_label="Forecast / Estimated Results",
            reporting_period=f"Forecast Period (Day 1–{duration})",
            forecast_rows_count=forecast_count,
            actual_rows_count=actual_count,
            kpis=[],
            ab_test_assessment="Forecast analytics awaiting Human Approval.",
            optimization_recommendations=[],
            feedback_to_strategy="",
        )

    kpis = [KpiSummaryItem(**item) for item in analytics_output.get("kpis", [])]
    return WorkflowAnalyticsResponse(
        run_id=run_id,
        data_status="SIMULATED",
        data_label="Forecast / Estimated Results",
        reporting_period=str(analytics_output.get("reporting_period", f"Forecast Period (Day 1–{duration})")),
        forecast_rows_count=int(analytics_output.get("forecast_rows_count", forecast_count)),
        actual_rows_count=int(analytics_output.get("actual_rows_count", actual_count)),
        kpis=kpis,
        ab_test_assessment=str(analytics_output.get("ab_test_assessment", "")),
        optimization_recommendations=list(analytics_output.get("optimization_recommendations") or []),
        feedback_to_strategy=str(analytics_output.get("feedback_to_strategy") or ""),
    )


@router.get("/{run_id}/report", response_model=FinalMarketingReport)
def get_workflow_report(
    run_id: str,
    settings: Settings = Depends(get_app_settings),
) -> FinalMarketingReport:
    """Retrieve the structured Campaign Intelligence Report for a workflow run."""
    record = get_workflow_run(run_id, db_path=settings.database_path)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow run not found.")
    report_data = record.get("final_report") or {}
    return FinalMarketingReport(**report_data)


@router.get("/analytics/low-reach-sample", response_model=LowReachAnalyticsResponse)
def get_low_reach_sample_analytics() -> LowReachAnalyticsResponse:
    """Return the clearly labelled SIMULATED Hari T-Shirt Store low-reach analytics scenario."""
    return analyze_low_reach_and_optimize(HARI_TSHIRT_LOW_REACH_SCENARIO)


@router.get("/analytics/latest", response_model=LowReachAnalyticsResponse)
def get_latest_saved_analytics(
    settings: Settings = Depends(get_app_settings),
) -> LowReachAnalyticsResponse:
    """Return the most recently persisted Low-Reach Analytics from SQLite, or the SIMULATED sample."""
    saved = get_latest_brief_analytics(db_path=settings.database_path)
    if saved is not None:
        return LowReachAnalyticsResponse(**saved)
    return analyze_low_reach_and_optimize(HARI_TSHIRT_LOW_REACH_SCENARIO)


@router.post("/analytics/low-reach-optimize", response_model=LowReachAnalyticsResponse)
def run_low_reach_optimization(
    payload: LowReachMetricsInput,
    brief_id: str | None = Query(default=None),
    settings: Settings = Depends(get_app_settings),
) -> LowReachAnalyticsResponse:
    """Compute KPIs, detect low target audience reach, generate recommendations, and persist to SQLite."""
    if payload.unique_audience_reached > payload.total_target_audience_count:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="unique_audience_reached cannot exceed total_target_audience_count.",
        )
    if payload.clicks > payload.impressions and payload.impressions > 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="clicks cannot exceed impressions.",
        )
    if round(payload.instagram_budget_share_pct + payload.facebook_budget_share_pct, 2) > 100.0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Combined Instagram and Facebook budget share cannot exceed 100%.",
        )
    result = analyze_low_reach_and_optimize(payload)
    if brief_id:
        save_brief_analytics(brief_id, result.model_dump(), db_path=settings.database_path)
    return result
