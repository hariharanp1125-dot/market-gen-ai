"""Blank generic Business Profile template & six-agent registry endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_app_settings
from app.config.settings import Settings
from app.database.db import (
    get_campaign_brief,
    get_latest_brief_analysis,
    get_latest_campaign_brief,
    save_brief_analysis,
    save_campaign_brief,
    update_campaign_brief,
)
from app.models.schemas import (
    AgentMetadataItem,
    BusinessAnalysisResponse,
    BusinessGoalInput,
    BusinessGoalTemplate,
    BusinessProfileDefaultResponse,
    CampaignBriefDraftPayload,
    CampaignBriefRecordResponse,
)
from app.services.brand_guard import DEFAULT_APPROVED_CTAS
from app.services.business_analyzer import analyze_campaign_brief

router = APIRouter(prefix="/business-profile", tags=["business-profile"])

DEFAULT_PROHIBITED_CLAIMS: tuple[str, ...] = (
    "Guaranteed jobs, placements, income, or outcomes",
    "Unverified certifications or accreditations",
    "Invented testimonials, ratings, partnerships, or discounts",
    "Invented statistics, unsupported superlatives, or false urgency",
)

SIX_AGENTS_METADATA: tuple[AgentMetadataItem, ...] = (
    AgentMetadataItem(
        order=1,
        id="market_research_agent",
        name="Market Research Agent",
        domain="Competitive & Category Intelligence",
    ),
    AgentMetadataItem(
        order=2,
        id="customer_intelligence_agent",
        name="Customer Intelligence Agent",
        domain="Audience & Persona Synthesis",
    ),
    AgentMetadataItem(
        order=3,
        id="marketing_strategy_agent",
        name="Marketing Strategy Agent",
        domain="Positioning, Channel Split & Campaign Roadmap",
    ),
    AgentMetadataItem(
        order=4,
        id="creative_content_agent",
        name="Creative Content Agent",
        domain="Brand-Aligned Copy & Single-Variable A/B Variants",
    ),
    AgentMetadataItem(
        order=5,
        id="campaign_execution_agent",
        name="Campaign Execution Agent",
        domain="Consented Form Governance & Campaign Preview Forecasting",
    ),
    AgentMetadataItem(
        order=6,
        id="analytics_optimization_agent",
        name="Analytics & Optimization Agent",
        domain="KPI Formulas, A/B Guardrails & Strategy Feedback",
    ),
)


@router.get("/default", response_model=BusinessProfileDefaultResponse)
def get_default_business_profile() -> BusinessProfileDefaultResponse:
    """Return a blank business-agnostic template, generic CTAs, and the six-agent registry."""
    return BusinessProfileDefaultResponse(
        data_label="Unverified Baseline",
        default_input=BusinessGoalTemplate(
            prohibited_claims=list(DEFAULT_PROHIBITED_CLAIMS),
        ),
        personas=[],
        competitors=[],
        benchmark_ads=[],
        approved_ctas=list(DEFAULT_APPROVED_CTAS),
        agents=list(SIX_AGENTS_METADATA),
    )


@router.post("/analyze", response_model=BusinessAnalysisResponse)
def analyze_submitted_campaign_brief(
    payload: BusinessGoalInput,
    brief_id: str | None = Query(default=None),
    settings: Settings = Depends(get_app_settings),
) -> BusinessAnalysisResponse:
    """Automatically analyze a submitted Campaign Brief and persist it to SQLite when brief_id is provided."""
    analysis = analyze_campaign_brief(payload)
    if brief_id:
        save_brief_analysis(brief_id, analysis.model_dump(), db_path=settings.database_path)
    return analysis


@router.get("/analysis/latest", response_model=BusinessAnalysisResponse | None)
def read_latest_saved_analysis(
    settings: Settings = Depends(get_app_settings),
) -> BusinessAnalysisResponse | None:
    """Retrieve the most recently persisted Business Analysis from SQLite."""
    data = get_latest_brief_analysis(db_path=settings.database_path)
    return BusinessAnalysisResponse(**data) if data is not None else None


def _has_meaningful_brief_content(payload: CampaignBriefDraftPayload) -> bool:
    return any(
        [
            payload.business_name.strip(),
            payload.industry.strip(),
            payload.location.strip(),
            payload.product_or_offer.strip(),
            payload.target_audience.strip(),
            payload.campaign_goal.strip(),
            payload.total_budget > 0,
        ]
    )


@router.post("/brief", response_model=CampaignBriefRecordResponse, status_code=status.HTTP_201_CREATED)
def create_campaign_brief(
    payload: CampaignBriefDraftPayload,
    settings: Settings = Depends(get_app_settings),
) -> CampaignBriefRecordResponse:
    """Persist a new Campaign Brief draft in SQLite."""
    if not _has_meaningful_brief_content(payload):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Cannot save an empty Campaign Brief. Enter at least one field first.",
        )
    record = save_campaign_brief(payload.model_dump(), db_path=settings.database_path)
    return CampaignBriefRecordResponse(**record)


@router.get("/brief/latest", response_model=CampaignBriefRecordResponse | None)
def read_latest_campaign_brief(
    settings: Settings = Depends(get_app_settings),
) -> CampaignBriefRecordResponse | None:
    """Retrieve the most recently saved Campaign Brief from SQLite."""
    record = get_latest_campaign_brief(db_path=settings.database_path)
    return CampaignBriefRecordResponse(**record) if record is not None else None


@router.get("/brief/{brief_id}", response_model=CampaignBriefRecordResponse)
def read_campaign_brief_by_id(
    brief_id: str,
    settings: Settings = Depends(get_app_settings),
) -> CampaignBriefRecordResponse:
    """Retrieve a specific saved Campaign Brief by ID."""
    record = get_campaign_brief(brief_id, db_path=settings.database_path)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign brief not found.")
    return CampaignBriefRecordResponse(**record)


@router.put("/brief/{brief_id}", response_model=CampaignBriefRecordResponse)
def modify_campaign_brief(
    brief_id: str,
    payload: CampaignBriefDraftPayload,
    settings: Settings = Depends(get_app_settings),
) -> CampaignBriefRecordResponse:
    """Update an existing Campaign Brief record in SQLite without mixing records."""
    if not _has_meaningful_brief_content(payload):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Cannot overwrite a saved Campaign Brief with empty values.",
        )
    updated = update_campaign_brief(brief_id, payload.model_dump(), db_path=settings.database_path)
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign brief not found.")
    return CampaignBriefRecordResponse(**updated)
