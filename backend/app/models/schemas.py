"""Pydantic domain models for MarketMind AI Day 1 workflow and handoff rules."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

DataLabel = Literal[
    "Sample Business Profile",
    "Unverified Baseline",
    "Forecast / Estimated Results",
    "Campaign Intelligence Report",
    "Verified Actuals",
]
BrandGuardDecision = Literal["PASS", "REVIEW", "REJECT"]
ApprovalDecision = Literal["PENDING", "APPROVED", "REVISION_REQUESTED", "REJECTED"]


class BusinessGoalInput(BaseModel):
    """Input payload collected from the business goal form."""

    business_name: str = Field(min_length=1)
    industry: str = Field(min_length=1)
    product_or_offer: str = Field(min_length=1)
    location: str = Field(min_length=1)
    target_audience: str = Field(min_length=1)
    campaign_goal: str = Field(min_length=1)
    campaign_duration_days: int = Field(ge=1, le=365)
    total_budget: float = Field(ge=0)
    target_registrations: int = Field(ge=1)
    primary_conversion: str = Field(min_length=1)
    secondary_conversion: str = Field(min_length=1)
    brand_tone: str = Field(min_length=1)
    approved_claims: list[str]
    prohibited_claims: list[str]
    human_approval_decision: ApprovalDecision = "APPROVED"


class CompetitorProfile(BaseModel):
    competitor_name: str
    relevant_courses: str
    target_audience: str
    level_and_format: str
    public_price_or_offer: str
    content_themes: str
    value_proposition: str
    cta_or_signup_journey: str
    source_url: str
    date_checked: str


class ResearchOutput(BaseModel):
    agent_name: str = "Market Research Agent"
    data_label: DataLabel = "Sample Business Profile"
    summary: str
    key_questions_to_validate: list[str]
    candidate_search_terms: list[str]
    competitors: list[CompetitorProfile]
    notes: str


class PersonaProfile(BaseModel):
    persona: str
    age_range: str
    profile_and_need: str
    barrier_or_motivation: str
    message_direction: str
    validation_status: Literal["HYPOTHESIS", "VALIDATED"] = "HYPOTHESIS"


class RetrievedSourceItem(BaseModel):
    chunk_id: str
    doc_id: str
    category: str
    title: str
    source: str
    section: str
    owner: str
    is_approved_claim: bool
    score: float
    retrieval_mode: Literal["chroma", "offline"]


class CalendarPhaseItem(BaseModel):
    days: str
    focus: str
    content: str


class CustomerOutput(BaseModel):
    agent_name: str = "Customer Intelligence Agent"
    data_label: DataLabel = "Sample Business Profile"
    priority_segment: str
    personas: list[PersonaProfile]
    objections: list[str]
    messaging_guidelines: list[str]
    retrieved_sources: list[RetrievedSourceItem] = Field(default_factory=list)


class ChannelSplitItem(BaseModel):
    channel: str
    budget_inr: float
    share_pct: float
    role: str


class StrategyOutput(BaseModel):
    agent_name: str = "Marketing Strategy Agent"
    data_label: DataLabel = "Sample Business Profile"
    positioning_statement: str
    channel_split: list[ChannelSplitItem]
    calendar_phases: list[CalendarPhaseItem]
    feasibility_warning: str
    retrieved_sources: list[RetrievedSourceItem] = Field(default_factory=list)


class ContentVariant(BaseModel):
    ad_id: str
    ad_variant: str
    angle: str
    target_persona: str
    channel: str
    headline: str
    body_copy: str
    cta: str
    ab_pair_id: str
    changed_variable: Literal["headline", "cta"]


class ContentOutput(BaseModel):
    agent_name: str = "Creative Content Agent"
    data_label: DataLabel = "Sample Business Profile"
    brand_tone_applied: str
    variants: list[ContentVariant]
    ab_test_rule_note: str
    retrieved_sources: list[RetrievedSourceItem] = Field(default_factory=list)


class BrandGuardCheckItem(BaseModel):
    ad_variant: str
    decision: BrandGuardDecision
    reasons: list[str]


class BrandGuardOutput(BaseModel):
    component_name: str = "Brand Guard Validator"
    overall_status: BrandGuardDecision
    passed_count: int
    review_count: int
    rejected_count: int
    checks: list[BrandGuardCheckItem]


class SimulatedChannelRow(BaseModel):
    channel: str
    ad_variant: str
    date: str
    impressions: int
    clicks: int
    landing_page_visitors: int
    leads: int
    registrations: int
    spend: float
    attributed_revenue: float | None = None
    data_status: Literal["SIMULATED", "REAL"] = "SIMULATED"
    reporting_period: str


class CampaignExecutionOutput(BaseModel):
    agent_name: str = "Campaign Execution Agent"
    data_label: DataLabel = "Forecast / Estimated Results"
    campaign_status: str
    signup_form_rules: dict[str, object]
    simulated_rows: list[SimulatedChannelRow]
    notes: str


class KpiSummaryItem(BaseModel):
    kpi_name: str
    value_display: str
    numeric_value: float | None
    numerator: float | None
    denominator: float | None
    formula: str
    target_display: str
    reporting_period: str
    data_status: Literal["SIMULATED", "REAL"] = "SIMULATED"


class AnalyticsOutput(BaseModel):
    agent_name: str = "Analytics & Optimization Agent"
    data_label: DataLabel = "Forecast / Estimated Results"
    reporting_period: str
    forecast_rows_count: int = 0
    actual_rows_count: int = 0
    kpis: list[KpiSummaryItem]
    ab_test_assessment: str
    optimization_recommendations: list[str]
    feedback_to_strategy: str


class FinalMarketingReport(BaseModel):
    data_label: DataLabel = "Campaign Intelligence Report"
    business_name: str
    location: str
    campaign_goal: str
    campaign_duration_days: int
    total_budget: float
    workflow_status: str
    approval_status: ApprovalDecision
    brand_guard_status: BrandGuardDecision
    executive_summary: str
    kpis: list[KpiSummaryItem]
    recommendations: list[str]
    disclaimer: str


class ProviderStatusResponse(BaseModel):
    gemini_configured: bool
    groq_configured: bool


class HealthResponse(BaseModel):
    status: Literal["ok"]
    app_name: str
    app_env: str
    database_connected: bool
    providers: ProviderStatusResponse


class AgentMetadataItem(BaseModel):
    order: int
    id: str
    name: str
    domain: str


class BusinessGoalTemplate(BaseModel):
    """Blank generic template returned by /business-profile/default without prefilled client data."""

    business_name: str = ""
    industry: str = ""
    product_or_offer: str = ""
    location: str = ""
    target_audience: str = ""
    campaign_goal: str = ""
    campaign_duration_days: int = 30
    total_budget: float = 0.0
    target_registrations: int = 100
    primary_conversion: str = "Completed sign-up or lead form"
    secondary_conversion: str = "General enquiry"
    brand_tone: str = "Professional, clear, helpful, honest"
    approved_claims: list[str] = Field(default_factory=list)
    prohibited_claims: list[str] = Field(default_factory=list)
    human_approval_decision: ApprovalDecision = "PENDING"


class BusinessProfileDefaultResponse(BaseModel):
    data_label: DataLabel = "Unverified Baseline"
    default_input: BusinessGoalTemplate
    personas: list[PersonaProfile]
    competitors: list[CompetitorProfile]
    benchmark_ads: list[dict[str, str]]
    approved_ctas: list[str]
    agents: list[AgentMetadataItem]


class ApprovalActionRequest(BaseModel):
    decision: ApprovalDecision
    feedback_note: str | None = Field(default=None, max_length=1000)


class WorkflowRunSummary(BaseModel):
    run_id: str
    created_at: str
    business_name: str
    campaign_goal: str
    total_budget: float
    campaign_duration_days: int
    approval_status: ApprovalDecision
    workflow_status: str
    data_status: Literal["SIMULATED", "REAL"]


class WorkflowRunListResponse(BaseModel):
    runs: list[WorkflowRunSummary]
    total: int


class WorkflowRunDetailResponse(BaseModel):
    run_id: str
    business_name: str
    location: str
    campaign_goal: str
    campaign_duration_days: int
    total_budget: float
    target_registrations: int
    approval_status: ApprovalDecision
    workflow_status: str
    campaign_status: str
    data_status: Literal["SIMULATED", "REAL"] = "SIMULATED"
    execution_trace: list[dict[str, object]]
    research_output: dict[str, object]
    customer_output: dict[str, object]
    strategy_output: dict[str, object]
    content_output: dict[str, object]
    campaign_plan_output: dict[str, object] = Field(default_factory=dict)
    brand_guard_output: dict[str, object]
    execution_output: dict[str, object]
    analytics_output: dict[str, object]
    feedback_to_strategy: str
    final_report: dict[str, object]
    errors: list[str]


class WorkflowAnalyticsResponse(BaseModel):
    run_id: str
    data_status: Literal["SIMULATED", "REAL"]
    data_label: DataLabel
    reporting_period: str
    forecast_rows_count: int
    actual_rows_count: int
    kpis: list[KpiSummaryItem]
    ab_test_assessment: str
    optimization_recommendations: list[str]
    feedback_to_strategy: str


class LowReachMetricsInput(BaseModel):
    """Validated input metrics for the Low Target Audience Reach analytics & optimization scenario."""

    business_name: str = Field(min_length=1)
    industry: str = Field(min_length=1)
    location: str = Field(min_length=1)
    products: str = Field(min_length=1)
    target_audience: str = Field(min_length=1)
    campaign_duration_days: int = Field(default=30, ge=1, le=365)
    total_target_audience_count: int = Field(default=10000, gt=0)
    unique_audience_reached: int = Field(ge=0)
    target_reach_pct: float = Field(default=80.0, gt=0.0, le=100.0)
    impressions: int = Field(ge=0)
    target_impressions: int = Field(default=25000, gt=0)
    clicks: int = Field(ge=0)
    target_clicks: int = Field(default=1000, gt=0)
    target_ctr_pct: float = Field(default=4.0, gt=0.0, le=100.0)
    customer_enquiries: int = Field(ge=0)
    target_enquiries: int = Field(default=200, gt=0)
    budget_spent: float = Field(ge=0.0)
    total_budget: float = Field(gt=0.0)
    instagram_budget_share_pct: float = Field(default=50.0, ge=0.0, le=100.0)
    facebook_budget_share_pct: float = Field(default=50.0, ge=0.0, le=100.0)
    use_llm: bool = True


class ReachAnalyticsKpiItem(BaseModel):
    kpi_key: str
    label: str
    current_value: float
    target_value: float
    current_display: str
    target_display: str
    progress_pct: float
    status: Literal["LOW", "WARNING", "ON_TRACK"]
    formula: str
    note: str


class ReachOptimizationRecommendation(BaseModel):
    id: str
    title: str
    detected_problem: str
    suggested_improvement: str
    reason: str
    expected_impact: str
    priority: Literal["HIGH", "MEDIUM", "LOW"] = "HIGH"


class MetricComparisonItem(BaseModel):
    metric_name: str
    unit: str
    before_value: float
    after_projected_value: float
    target_value: float
    before_display: str
    after_projected_display: str
    target_display: str
    delta_display: str
    status: Literal["LOW", "WARNING", "ON_TRACK"]


class ChannelBudgetAllocationItem(BaseModel):
    channel: str
    current_share_pct: float
    current_amount_inr: float
    projected_share_pct: float
    projected_amount_inr: float


class LowReachAnalyticsResponse(BaseModel):
    scenario_name: str
    data_status: Literal["SIMULATED"] = "SIMULATED"
    data_label: str = "SIMULATED CAMPAIGN DATA – NOT REAL AD PLATFORM RESULTS"
    projection_label: str = "SIMULATED PROJECTION – NOT ACTUAL RESULTS"
    business_profile: dict[str, object]
    metrics: dict[str, float | int]
    kpis: list[ReachAnalyticsKpiItem]
    low_reach_detected: bool
    detected_issues: list[str]
    recommendations: list[ReachOptimizationRecommendation]
    recommendation_source: Literal["LLM", "RULE_BASED_FALLBACK"]
    recommendation_source_label: str
    comparison: list[MetricComparisonItem]
    channel_budget_allocation: list[ChannelBudgetAllocationItem]
    disclaimer: str


class AnalysisOverviewSection(BaseModel):
    business_name: str
    business_type: str
    products_or_services: str
    location: str
    target_customers: str
    campaign_objective: str
    primary_conversion: str
    data_label: str = "User-Submitted Input"


class AudienceAnalysisSection(BaseModel):
    is_clearly_defined: bool
    clarity_status: Literal["CLEAR", "NEEDS_REFINEMENT", "TOO_BROAD"]
    suitability_assessment: str
    missing_details: list[str]
    suggested_segments: list[str]


class MarketAnalysisSection(BaseModel):
    market_trends: list[str]
    potential_competitors: list[str]
    opportunities: list[str]
    missing_information: list[str]
    provenance_note: str


class BudgetChannelAllocation(BaseModel):
    channel: str
    share_pct: float
    amount_inr: float
    purpose: str


class BudgetAnalysisSection(BaseModel):
    total_budget: float
    campaign_duration_days: int
    daily_budget: float
    cost_per_target_conversion: float
    is_reasonable: bool
    assessment_status: Literal["REASONABLE", "TIGHT", "VERY_TIGHT"]
    assessment_note: str
    channel_split: list[BudgetChannelAllocation]
    allocation_rationale: str


class CampaignGoalAnalysisSection(BaseModel):
    target_conversions: int
    campaign_duration_days: int
    required_conversions_per_day: float
    is_realistic: bool
    feasibility_status: Literal["REALISTIC", "CHALLENGING", "AMBITIOUS"]
    assessment_note: str
    missing_assumptions: list[str]
    potential_challenges: list[str]


class IdentifiedProblemItem(BaseModel):
    code: str
    title: str
    severity: Literal["HIGH", "MEDIUM", "LOW"]
    detail: str


class BusinessRecommendationItem(BaseModel):
    id: str
    category: str
    title: str
    recommendation: str
    why: str
    priority: Literal["HIGH", "MEDIUM", "LOW"]


class SuggestedStrategySection(BaseModel):
    summary: str
    recommended_platforms: list[str]
    phases: list[CalendarPhaseItem]
    primary_kpis_to_track: list[str]


class AnalyticsHandoffSection(BaseModel):
    agent_name: str = "Analytics & Optimization Agent"
    performance_data_available: bool = False
    missing_performance_metrics: list[str]
    monitoring_thresholds: list[str]
    readiness_summary: str
    note: str


class BusinessAnalysisResponse(BaseModel):
    analysis_source: Literal["LLM", "RULE_BASED_FALLBACK"]
    analysis_source_label: str
    data_provenance_summary: dict[str, str]
    business_overview: AnalysisOverviewSection
    target_audience_analysis: AudienceAnalysisSection
    market_analysis: MarketAnalysisSection
    budget_analysis: BudgetAnalysisSection
    campaign_goal_analysis: CampaignGoalAnalysisSection
    identified_problems: list[IdentifiedProblemItem]
    recommendations: list[BusinessRecommendationItem]
    suggested_strategy: SuggestedStrategySection
    analytics_handoff: AnalyticsHandoffSection


class CampaignBriefDraftPayload(BaseModel):
    """Payload for saving or updating a Campaign Brief draft in SQLite."""

    business_name: str = ""
    industry: str = ""
    product_or_offer: str = ""
    location: str = ""
    target_audience: str = ""
    campaign_goal: str = ""
    campaign_duration_days: int = Field(default=30, ge=1, le=365)
    total_budget: float = Field(default=0.0, ge=0.0)
    target_registrations: int = Field(default=100, ge=1)
    primary_conversion: str = "Completed sign-up or lead form"
    secondary_conversion: str = "General enquiry"
    brand_tone: str = "Professional, clear, helpful, honest"
    approved_claims: list[str] = Field(default_factory=list)
    prohibited_claims: list[str] = Field(default_factory=list)
    human_approval_decision: ApprovalDecision = "PENDING"


class CampaignBriefRecordResponse(CampaignBriefDraftPayload):
    """Persisted Campaign Brief record returned from SQLite with linked analysis & analytics."""

    brief_id: str
    created_at: str
    updated_at: str
    analysis: dict[str, object] | None = None
    analytics: dict[str, object] | None = None


class CustomerRegistrationInput(BaseModel):
    """Validated sign-up form payload obeying Consent & Sign-Up Form Rules.

    NOTE: email_consent MUST be present in the schema (default False) and is OPTIONAL
    for registration — customers are allowed to register when email_consent is False.
    """

    full_name: str = Field(min_length=1)
    email: str = Field(min_length=3)
    audience_segment: str = Field(min_length=1)
    offer_interest: str = Field(min_length=1)
    email_consent: bool = False
    city: str | None = None
    utm_source: str | None = None


class CustomerRegistrationResponse(BaseModel):
    registration_id: str
    created_at: str
    full_name: str
    email: str
    email_normalized: str
    audience_segment: str
    offer_interest: str
    email_consent: bool
    marketing_emails_allowed: bool
    city: str | None = None
    utm_source: str | None = None
    is_duplicate: bool
    counted_as_conversion: bool
    email_action: str
    simulation_disclosure: str


class RegistrationListResponse(BaseModel):
    registrations: list[CustomerRegistrationResponse]
    total_registrations: int
    consented_count: int
    non_consented_count: int
    signup_form_rules: dict[str, object]
    simulation_disclosure: str
