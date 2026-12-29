"""Automatic business analysis service executed after Campaign Brief submission."""

from __future__ import annotations

from pydantic import BaseModel

from app.agents.analytics_optimizer_agent import evaluate_brief_readiness
from app.models.schemas import (
    AnalysisOverviewSection,
    AudienceAnalysisSection,
    BudgetAnalysisSection,
    BudgetChannelAllocation,
    BusinessAnalysisResponse,
    BusinessGoalInput,
    BusinessRecommendationItem,
    CalendarPhaseItem,
    CampaignGoalAnalysisSection,
    IdentifiedProblemItem,
    MarketAnalysisSection,
    SuggestedStrategySection,
)
from app.services.llm_gateway import get_llm_gateway

_BROAD_AUDIENCE_TERMS = {
    "everyone",
    "all",
    "anyone",
    "all people",
    "general public",
    "people",
    "customers",
    "users",
    "everybody",
    "india",
}

_BROAD_LOCATION_TERMS = {
    "everywhere",
    "all",
    "global",
    "worldwide",
    "anywhere",
    "online",
    "pan india",
    "india",
}


class _AnalysisNarrativeLLM(BaseModel):
    market_trends: list[str]
    opportunities: list[str]
    recommendations: list[BusinessRecommendationItem]


def _classify_industry_bucket(industry: str, product: str) -> str:
    combined = f"{industry} {product}".lower()
    if any(k in combined for k in ("fashion", "apparel", "t-shirt", "clothing", "wear", "boutique", "jewel", "shoe")):
        return "fashion_retail"
    if any(k in combined for k in ("food", "cafe", "coffee", "restaurant", "bakery", "catering")):
        return "food_beverage"
    if any(k in combined for k in ("saas", "software", "b2b", "enterprise", "platform", "app", "cloud", "ai ")):
        return "b2b_saas"
    if any(k in combined for k in ("education", "edtech", "course", "training", "coding", "coaching", "academy")):
        return "education"
    if any(k in combined for k in ("health", "clinic", "dental", "fitness", "gym", "wellness")):
        return "health_wellness"
    return "general"


def _build_channel_split(bucket: str, total_budget: float) -> tuple[list[BudgetChannelAllocation], str, list[str]]:
    if bucket == "fashion_retail":
        specs = [
            ("Instagram (Reels & Stories)", 55.0, "Visual discovery for apparel collections, combos, and local shoppers."),
            ("Facebook (Local Reach & Retargeting)", 25.0, "Broad local awareness and retargeting engaged viewers."),
            ("WhatsApp / Local Community Outreach", 20.0, "Direct catalogue sharing, repeat buyers, and fast enquiry conversion."),
        ]
        rationale = (
            "Fashion & apparel relies heavily on visual discovery; allocating the majority to Instagram "
            "maximizes product appeal while Facebook and WhatsApp convert local enquiries."
        )
        platforms = ["Instagram Reels & Stories", "Facebook Local Ads", "WhatsApp Business"]
    elif bucket == "food_beverage":
        specs = [
            ("Instagram (Reels & Local Geo-Ads)", 50.0, "Food photography, short Reels, and impulse local visits."),
            ("Google Business / Local Search", 30.0, "Capture high-intent 'near me' searches around your area."),
            ("Facebook & Community Groups", 20.0, "Event promos, offers, and neighbourhood word-of-mouth."),
        ]
        rationale = (
            "Local food & beverage benefits from high visual cravings on Instagram paired with "
            "high-intent local search discovery."
        )
        platforms = ["Instagram Local Ads", "Google Business Profile", "Facebook Ads"]
    elif bucket == "b2b_saas":
        specs = [
            ("Google Search (High-Intent)", 40.0, "Capture buyers actively searching for solutions."),
            ("LinkedIn Ads", 40.0, "Role, industry, and company-size targeting for decision makers."),
            ("Content & Email Nurture", 20.0, "Case studies, demos, and retargeting follow-ups."),
        ]
        rationale = (
            "B2B and SaaS buyers evaluate solutions deliberately; balancing high-intent Search with "
            "decision-maker targeting on LinkedIn focuses spend on qualified leads."
        )
        platforms = ["Google Search", "LinkedIn Ads", "Email Nurture"]
    elif bucket == "education":
        specs = [
            ("Instagram & YouTube Shorts", 45.0, "Short educational previews and student discovery."),
            ("Google Search", 30.0, "Capture active learners searching for courses nearby."),
            ("Community & College Outreach", 25.0, "Campus groups, webinars, and referral sign-ups."),
        ]
        rationale = (
            "Education campaigns convert best when combining short-form discovery with high-intent "
            "search and trusted peer/campus communities."
        )
        platforms = ["Instagram & YouTube Shorts", "Google Search", "Campus/Community Groups"]
    elif bucket == "health_wellness":
        specs = [
            ("Google Search & Local Maps", 45.0, "Reach users actively looking for nearby clinics/services."),
            ("Instagram & Facebook Local", 35.0, "Build trust with educational posts and patient-friendly tips."),
            ("WhatsApp / SMS Follow-up", 20.0, "Convert enquiries into confirmed appointments."),
        ]
        rationale = (
            "Health and wellness rely on local intent and trust-building; pairing Search with informative "
            "social content protects lead quality."
        )
        platforms = ["Google Local Search", "Instagram & Facebook", "WhatsApp Business"]
    else:
        specs = [
            ("Instagram & Facebook Ads", 50.0, "Balanced discovery and retargeting across local audiences."),
            ("Google Search", 30.0, "Capture active demand from users searching for your offer."),
            ("Direct / Community Channels", 20.0, "Organic referrals, WhatsApp, and consented follow-ups."),
        ]
        rationale = (
            "A balanced mix tests social discovery against search intent while reserving budget for "
            "low-cost direct follow-up channels."
        )
        platforms = ["Instagram & Facebook", "Google Search", "WhatsApp / Community"]

    allocations: list[BudgetChannelAllocation] = []
    allocated_running = 0.0
    for idx, (channel, share_pct, purpose) in enumerate(specs):
        if idx == len(specs) - 1:
            amount = round(max(total_budget - allocated_running, 0.0), 2)
        else:
            amount = round(total_budget * share_pct / 100.0, 2)
            allocated_running += amount
        allocations.append(
            BudgetChannelAllocation(
                channel=channel,
                share_pct=share_pct,
                amount_inr=amount,
                purpose=purpose,
            )
        )
    return allocations, rationale, platforms


def _analyze_audience(payload: BusinessGoalInput, bucket: str) -> AudienceAnalysisSection:
    raw = payload.target_audience.strip()
    lower = raw.lower()
    words = [w for w in lower.replace(",", " ").replace("&", " ").split() if w]

    is_too_broad = lower in _BROAD_AUDIENCE_TERMS or len(words) < 3
    missing_details: list[str] = []

    has_age_hint = any(
        tok in lower
        for tok in ("age", "18", "20", "25", "30", "student", "graduate", "young", "senior", "teen", "working", "professional", "parent")
    )
    has_behavior_or_need = any(
        tok in lower
        for tok in ("who", "looking", "interested", "buyer", "founder", "shopper", "casual", "budget", "premium", "repeat", "fitness", "tech")
    )

    if not has_age_hint:
        missing_details.append("Age range or life stage (e.g., 18–24, 25–40).")
    if not has_behavior_or_need:
        missing_details.append("Buying intent, interests, or pain points.")
    if payload.location.strip().lower() in _BROAD_LOCATION_TERMS:
        missing_details.append("Specific city, neighbourhood, or service radius for geo-targeting.")

    if is_too_broad:
        clarity_status = "TOO_BROAD"
        is_clearly_defined = False
    elif len(missing_details) >= 2:
        clarity_status = "NEEDS_REFINEMENT"
        is_clearly_defined = False
    else:
        clarity_status = "CLEAR"
        is_clearly_defined = True

    if bucket == "fashion_retail":
        suggested_segments = [
            "Value-conscious college students looking for trendy everyday wear & combo offers",
            "Young working professionals (22–34) seeking smart-casual weekend outfits",
            "Local repeat shoppers interested in seasonal drops and WhatsApp offers",
        ]
    elif bucket == "b2b_saas":
        suggested_segments = [
            "Founders / heads of operations at growing SMBs (10–100 employees)",
            "Team leads actively comparing tools to cut manual workflow time",
            "Warm retargeting visitors who viewed pricing or feature pages",
        ]
    elif bucket == "education":
        suggested_segments = [
            "Final-year college students seeking practical portfolio skills",
            "Fresh graduates preparing for entry-level roles",
            "Career-switchers looking for structured beginner programs",
        ]
    elif bucket == "food_beverage":
        suggested_segments = [
            "Nearby office commuters and professionals during peak hours",
            "College groups and weekend casual diners within 3–5 km",
            "Repeat local customers responding to combo/loyalty offers",
        ]
    else:
        suggested_segments = [
            f"Primary local buyers in {payload.location} matching '{raw}'",
            "High-intent searchers actively looking for similar offers",
            "Warm engagers (profile visitors, video viewers, past enquirers)",
        ]

    suitability = (
        f"'{raw}' appears relevant to {payload.product_or_offer}, "
        + (
            "but it is currently too broad for efficient ad targeting."
            if clarity_status == "TOO_BROAD"
            else "and adding age, intent, and location boundaries will improve targeting precision."
            if clarity_status == "NEEDS_REFINEMENT"
            else "with enough context to split into focused test ad sets."
        )
    )

    return AudienceAnalysisSection(
        is_clearly_defined=is_clearly_defined,
        clarity_status=clarity_status,  # type: ignore[arg-type]
        suitability_assessment=suitability,
        missing_details=missing_details,
        suggested_segments=suggested_segments,
    )


def _analyze_market_rule_based(payload: BusinessGoalInput, bucket: str) -> tuple[list[str], list[str]]:
    if bucket == "fashion_retail":
        trends = [
            "Short-form visual video (Instagram Reels/Stories) drives discovery for casual apparel.",
            "Value bundles and combo offers improve perceived affordability and basket size.",
            "Fast mobile-first enquiry journeys (WhatsApp/DM) reduce drop-off vs long forms.",
        ]
        opportunities = [
            f"Geo-focused campaigns around {payload.location} can highlight quick availability and local offers.",
            f"Tailored messaging for {payload.target_audience} differentiates {payload.business_name} from generic national brands.",
            "Testing combo-offer creatives against single-product creatives helps identify stronger hooks.",
        ]
    elif bucket == "b2b_saas":
        trends = [
            "Buyers research independently before booking a demo or sales call.",
            "Clear ROI, workflow demos, and transparent proof outperform generic feature lists.",
        ]
        opportunities = [
            f"Position {payload.product_or_offer} around one specific problem solved for {payload.target_audience}.",
            "Pair high-intent Search with targeted retargeting content.",
        ]
    elif bucket == "education":
        trends = [
            "Learners strongly prefer hands-on outcomes and low-friction introductory sessions.",
            "Peer testimonials and transparent curriculum previews build enrollment trust.",
        ]
        opportunities = [
            f"Run local awareness around campuses in {payload.location} with a clear free-intro or demo CTA.",
            "Separate beginner vs career-ready messaging to boost relevance.",
        ]
    else:
        trends = [
            "Mobile-first discovery and clear, low-friction CTAs improve enquiry conversion rates.",
            "Local relevance and transparent pricing/value propositions increase ad engagement.",
        ]
        opportunities = [
            f"Focus messaging on specific benefits of {payload.product_or_offer} for {payload.target_audience} in {payload.location}.",
            "Use A/B testing on headlines and visuals to find winning hooks early.",
        ]
    return trends, opportunities


def _identify_problems(
    payload: BusinessGoalInput,
    audience: AudienceAnalysisSection,
    daily_budget: float,
    cost_per_target: float,
    req_conv_per_day: float,
) -> list[IdentifiedProblemItem]:
    problems: list[IdentifiedProblemItem] = []
    loc_lower = payload.location.strip().lower()
    offer_lower = payload.product_or_offer.strip().lower()

    if audience.clarity_status == "TOO_BROAD":
        problems.append(
            IdentifiedProblemItem(
                code="BROAD_AUDIENCE",
                title="Target audience is too broad",
                severity="HIGH",
                detail=(
                    f"'{payload.target_audience}' lacks narrow demographic or intent signals, which can "
                    "dilute reach and waste budget on low-intent impressions."
                ),
            )
        )
    elif audience.clarity_status == "NEEDS_REFINEMENT":
        problems.append(
            IdentifiedProblemItem(
                code="AUDIENCE_NEEDS_REFINEMENT",
                title="Target audience needs finer segmentation",
                severity="MEDIUM",
                detail=(
                    f"Missing details ({', '.join(audience.missing_details)}) reduce ad platform targeting accuracy."
                ),
            )
        )

    if loc_lower in _BROAD_LOCATION_TERMS or len(loc_lower) < 3:
        problems.append(
            IdentifiedProblemItem(
                code="UNCLEAR_LOCATION",
                title="Location targeting is unclear",
                severity="HIGH",
                detail=(
                    f"'{payload.location}' is too broad for precise local geo-targeting; specify target cities, "
                    "neighbourhoods, or radius."
                ),
            )
        )

    if cost_per_target < 60.0 or daily_budget < 250.0:
        problems.append(
            IdentifiedProblemItem(
                code="TIGHT_BUDGET",
                title="Campaign budget may be insufficient",
                severity="HIGH" if cost_per_target < 40.0 else "MEDIUM",
                detail=(
                    f"₹{payload.total_budget:,.0f} over {payload.campaign_duration_days} days equals "
                    f"₹{daily_budget:,.2f}/day and ₹{cost_per_target:,.2f} per target conversion "
                    "(tight margin for paid acquisition alone without strong organic support)."
                ),
            )
        )

    if payload.campaign_duration_days < 14:
        problems.append(
            IdentifiedProblemItem(
                code="SHORT_DURATION",
                title="Campaign duration may be too short",
                severity="MEDIUM",
                detail=(
                    f"{payload.campaign_duration_days} days leaves limited time for ad platforms to exit the "
                    "learning phase, run A/B tests, and optimize delivery."
                ),
            )
        )

    if req_conv_per_day >= 5.0:
        problems.append(
            IdentifiedProblemItem(
                code="AGGRESSIVE_GOAL",
                title="Campaign goal may be difficult to achieve",
                severity="HIGH" if req_conv_per_day >= 10.0 else "MEDIUM",
                detail=(
                    f"Reaching {payload.target_registrations:,} conversions in {payload.campaign_duration_days} "
                    f"days requires ~{req_conv_per_day:.2f} conversions every single day."
                ),
            )
        )

    has_offer_hook = any(
        tok in offer_lower
        for tok in ("combo", "offer", "discount", "free", "trial", "demo", "bundle", "printed", "pack", "limited", "starter")
    )
    if not has_offer_hook or len(payload.product_or_offer.strip()) < 15:
        problems.append(
            IdentifiedProblemItem(
                code="OFFER_HOOK_WEAK",
                title="Product offer may lack a strong conversion hook",
                severity="MEDIUM",
                detail=(
                    f"'{payload.product_or_offer}' does not clearly highlight a compelling incentive "
                    "(such as a bundle, free preview, or clear value promise) to trigger immediate enquiries."
                ),
            )
        )

    if payload.total_budget < 5000.0:
        problems.append(
            IdentifiedProblemItem(
                code="CHANNEL_SPREAD_RISK",
                title="Splitting a small budget across too many channels",
                severity="LOW",
                detail=(
                    "Spreading a compact budget across multiple ad platforms can prevent any single channel "
                    "from gathering enough data to optimize effectively."
                ),
            )
        )

    return problems


def _build_rule_based_recommendations(
    payload: BusinessGoalInput,
    bucket: str,
    daily_budget: float,
    cost_per_target: float,
    req_conv_per_day: float,
    platforms: list[str],
) -> list[BusinessRecommendationItem]:
    platform_str = ", ".join(platforms)
    return [
        BusinessRecommendationItem(
            id="rec-audience",
            category="Target Audience",
            title="Refine and split target audience segments",
            recommendation=(
                f"Break '{payload.target_audience}' into 2–3 distinct ad sets with clear age ranges, "
                f"interests, and tight geo-targeting around {payload.location}."
            ),
            why=(
                f"Separating segments helps ad platforms learn which buyers convert best for "
                f"{payload.product_or_offer} instead of diluting reach across mixed audiences."
            ),
            priority="HIGH",
        ),
        BusinessRecommendationItem(
            id="rec-positioning",
            category="Product Positioning",
            title="Sharpen your offer and value proposition",
            recommendation=(
                f"Lead every ad with one concrete reason to enquire about {payload.product_or_offer} "
                "(e.g., combo savings, clear quality cue, or risk-free intro/demo) and avoid generic taglines."
            ),
            why=(
                "A specific, benefit-first offer improves click-through rate (CTR) and converts casual "
                f"viewers into {payload.primary_conversion.lower()}."
            ),
            priority="HIGH",
        ),
        BusinessRecommendationItem(
            id="rec-platforms",
            category="Platforms",
            title="Focus on the most suitable advertising platforms",
            recommendation=(
                f"Prioritize {platform_str} rather than spreading ₹{payload.total_budget:,.0f} "
                "across too many channels at once."
            ),
            why=(
                f"At ₹{daily_budget:,.2f}/day, concentrating budget on platforms matched to "
                f"{payload.industry} gives algorithms enough signal to optimize efficiently."
            ),
            priority="HIGH",
        ),
        BusinessRecommendationItem(
            id="rec-content",
            category="Content Ideas",
            title="Launch creative formats designed for quick attention",
            recommendation=(
                "Test short vertical videos/Reels showing real product use or benefits alongside "
                "clean carousel/static offer cards, using one clear CTA per ad."
                if bucket in ("fashion_retail", "food_beverage", "education", "health_wellness")
                else "Test problem-solution carousels, short product walkthrough clips, and clear outcome headlines."
            ),
            why=(
                "Visual hooks earn higher attention in crowded feeds and let you run clean single-variable "
                "A/B tests on headlines and imagery."
            ),
            priority="MEDIUM",
        ),
        BusinessRecommendationItem(
            id="rec-budget",
            category="Budget Optimization",
            title="Protect daily spend with phased testing",
            recommendation=(
                f"Reserve 20–30% of ₹{payload.total_budget:,.0f} for the initial learning/testing week, "
                "pause underperforming ad sets early, and shift budget to the lowest cost-per-enquiry winner."
            ),
            why=(
                f"With an implied target of ₹{cost_per_target:,.2f} per conversion, cutting weak ads quickly "
                "prevents wasting limited daily budget."
            ),
            priority="HIGH",
        ),
        BusinessRecommendationItem(
            id="rec-enquiries",
            category="Enquiry Conversion",
            title="Reduce friction to capture more enquiries",
            recommendation=(
                f"Use a short, mobile-friendly enquiry flow (or instant WhatsApp/DM reply template) "
                "with pre-filled interest options to hit the ~"
                f"{req_conv_per_day:.2f} conversions/day pace."
            ),
            why=(
                "Every extra form field drops mobile conversion rate; faster replies convert warm intent "
                "before shoppers lose interest."
            ),
            priority="MEDIUM",
        ),
    ]


def analyze_campaign_brief(payload: BusinessGoalInput) -> BusinessAnalysisResponse:
    """Run automatic structured business analysis immediately after Campaign Brief submission."""
    duration = max(payload.campaign_duration_days, 1)
    target_conv = max(payload.target_registrations, 1)
    daily_budget = round(payload.total_budget / duration, 2)
    cost_per_target = round(payload.total_budget / target_conv, 2)
    req_conv_per_day = round(target_conv / duration, 2)

    bucket = _classify_industry_bucket(payload.industry, payload.product_or_offer)
    audience_section = _analyze_audience(payload, bucket)
    channel_split, allocation_rationale, platforms = _build_channel_split(bucket, payload.total_budget)

    if cost_per_target >= 100.0 and daily_budget >= 300.0:
        budget_status = "REASONABLE"
        is_budget_reasonable = True
        budget_note = (
            f"₹{daily_budget:,.2f}/day (₹{cost_per_target:,.2f} implied per target conversion) gives reasonable "
            "room to test creatives and scale winning ad sets."
        )
    elif cost_per_target >= 45.0:
        budget_status = "TIGHT"
        is_budget_reasonable = True
        budget_note = (
            f"₹{daily_budget:,.2f}/day (₹{cost_per_target:,.2f} implied per target conversion) is workable "
            "but tight — prioritize high-intent segments and organic/WhatsApp follow-up."
        )
    else:
        budget_status = "VERY_TIGHT"
        is_budget_reasonable = False
        budget_note = (
            f"₹{daily_budget:,.2f}/day (₹{cost_per_target:,.2f} implied per target conversion) is very tight "
            "for paid ads alone; supplement with organic content, referrals, or adjust the conversion target."
        )

    if req_conv_per_day <= 3.0 and is_budget_reasonable:
        goal_status = "REALISTIC"
        is_goal_realistic = True
        goal_note = (
            f"Target requires ~{req_conv_per_day:.2f} conversions/day over {duration} days, which is realistic "
            "with focused targeting and consistent follow-up."
        )
    elif req_conv_per_day <= 7.0:
        goal_status = "CHALLENGING"
        is_goal_realistic = False
        goal_note = (
            f"Target requires ~{req_conv_per_day:.2f} conversions/day over {duration} days — achievable only "
            "with strong creative CTR, tight local targeting, and fast enquiry handling."
        )
    else:
        goal_status = "AMBITIOUS"
        is_goal_realistic = False
        goal_note = (
            f"Target requires ~{req_conv_per_day:.2f} conversions/day over {duration} days, which is aggressive "
            f"relative to ₹{daily_budget:,.2f}/day spend."
        )

    problems = _identify_problems(
        payload,
        audience_section,
        daily_budget,
        cost_per_target,
        req_conv_per_day,
    )

    fallback_trends, fallback_opportunities = _analyze_market_rule_based(payload, bucket)
    fallback_recs = _build_rule_based_recommendations(
        payload,
        bucket,
        daily_budget,
        cost_per_target,
        req_conv_per_day,
        platforms,
    )

    analysis_source = "RULE_BASED_FALLBACK"
    analysis_source_label = "Rule-based fallback (LLM unavailable or offline mode)"
    market_trends = fallback_trends
    opportunities = fallback_opportunities
    recommendations = fallback_recs

    gateway = get_llm_gateway()
    llm_result = gateway.generate_structured(
        system_instruction=(
            "You are MarketMind AI's Business Strategy Analyst. Analyze ONLY the user's submitted "
            "Campaign Brief. Never invent competitor names, live statistics, or real ad results. "
            "Provide concise market_trends, opportunities, and exactly 6 recommendations where each "
            "recommendation clearly explains WHY it is suggested."
        ),
        prompt=(
            f"Business: {payload.business_name} | Industry: {payload.industry}\n"
            f"Location: {payload.location} | Offer: {payload.product_or_offer}\n"
            f"Target Audience: {payload.target_audience}\n"
            f"Goal: {payload.campaign_goal} ({target_conv} conversions in {duration} days, "
            f"{req_conv_per_day}/day)\n"
            f"Budget: ₹{payload.total_budget:,.2f} (₹{daily_budget:,.2f}/day, ₹{cost_per_target:,.2f}/target)\n"
            f"Identified problems: {'; '.join(p.title for p in problems) or 'None flagged'}"
        ),
        schema=_AnalysisNarrativeLLM,
        offline_builder=lambda: _AnalysisNarrativeLLM(
            market_trends=fallback_trends,
            opportunities=fallback_opportunities,
            recommendations=fallback_recs,
        ),
    )
    if llm_result.provider not in ("offline", "fallback") and llm_result.data.recommendations:
        analysis_source = "LLM"
        analysis_source_label = f"AI-generated via LLM ({llm_result.provider})"
        market_trends = llm_result.data.market_trends or fallback_trends
        opportunities = llm_result.data.opportunities or fallback_opportunities
        recommendations = llm_result.data.recommendations

    overview = AnalysisOverviewSection(
        business_name=payload.business_name,
        business_type=payload.industry,
        products_or_services=payload.product_or_offer,
        location=payload.location,
        target_customers=payload.target_audience,
        campaign_objective=payload.campaign_goal,
        primary_conversion=payload.primary_conversion,
        data_label="User-Submitted Input",
    )

    market_section = MarketAnalysisSection(
        market_trends=market_trends,
        potential_competitors=[],
        opportunities=opportunities,
        missing_information=[
            f"Verified local competitors in {payload.location} (requires live market audit).",
            "Historical ad performance (baseline CTR, CPC, and landing-page conversion rate).",
            "Average order value (AOV) and repeat purchase rate needed to project ROAS.",
        ],
        provenance_note=(
            "Unverified Baseline — MarketMind AI does not invent competitor names or live market citations "
            "without verified external data."
        ),
    )

    budget_section = BudgetAnalysisSection(
        total_budget=round(payload.total_budget, 2),
        campaign_duration_days=duration,
        daily_budget=daily_budget,
        cost_per_target_conversion=cost_per_target,
        is_reasonable=is_budget_reasonable,
        assessment_status=budget_status,  # type: ignore[arg-type]
        assessment_note=budget_note,
        channel_split=channel_split,
        allocation_rationale=allocation_rationale,
    )

    goal_section = CampaignGoalAnalysisSection(
        target_conversions=target_conv,
        campaign_duration_days=duration,
        required_conversions_per_day=req_conv_per_day,
        is_realistic=is_goal_realistic,
        feasibility_status=goal_status,  # type: ignore[arg-type]
        assessment_note=goal_note,
        missing_assumptions=[
            "Baseline audience reach rate and estimated unique local pool size.",
            "Expected CTR (%) for creatives and landing page / enquiry conversion rate (%).",
            "Historical Cost per Lead (CPL) from past campaigns (if any).",
        ],
        potential_challenges=[
            p.title for p in problems
        ]
        or [
            "Creative fatigue if the same ad visuals run throughout the full campaign window.",
            "Slow response times to incoming enquiries can lower actual conversion rate.",
        ],
    )

    # Dynamic 3-phase strategy scaled to campaign duration
    p1_end = max(1, duration // 4)
    p2_end = max(p1_end + 1, (duration * 3) // 4)
    strategy_section = SuggestedStrategySection(
        summary=(
            f"Focus {payload.business_name} on high-relevance local targeting in {payload.location} "
            f"across {', '.join(platforms)}, testing clear offer creatives before scaling winning ad sets."
        ),
        recommended_platforms=platforms,
        phases=[
            CalendarPhaseItem(
                days=f"Day 1–{p1_end}",
                focus="Launch & Creative Testing",
                content=(
                    f"Launch 2–3 segmented ad sets for {payload.target_audience} with single-variable "
                    "A/B creative tests highlighting the core offer."
                ),
            ),
            CalendarPhaseItem(
                days=f"Day {p1_end + 1}–{p2_end}",
                focus="Optimize & Reallocate Budget",
                content=(
                    "Pause low-CTR ads, shift spend toward the best cost-per-enquiry segment, and "
                    "follow up promptly with warm enquiries."
                ),
            ),
            CalendarPhaseItem(
                days=f"Day {p2_end + 1}–{duration}" if p2_end < duration else f"Day {duration}",
                focus="Retarget & Scale Winners",
                content=(
                    "Retarget engaged viewers with reminder/combo messaging and preserve final-week "
                    "budget for top-performing creatives."
                ),
            ),
        ],
        primary_kpis_to_track=[
            "Unique Audience Reach & Reach %",
            "Impressions & Frequency",
            "Clicks & Click-Through Rate (CTR)",
            "Customer Enquiries / Conversions",
            "Cost per Enquiry (CPL)",
        ],
    )

    analytics_handoff = evaluate_brief_readiness(
        payload,
        daily_budget=daily_budget,
        cost_per_target_conversion=cost_per_target,
        identified_problem_titles=[p.title for p in problems],
        actual_metrics=None,
    )

    return BusinessAnalysisResponse(
        analysis_source=analysis_source,  # type: ignore[arg-type]
        analysis_source_label=analysis_source_label,
        data_provenance_summary={
            "verified_inputs": "Submitted Campaign Brief fields (business, offer, location, audience, budget, duration, goal).",
            "assumptions": "Channel splits, feasibility thresholds, and segment ideas are heuristic planning baselines.",
            "recommendations": "Actionable advice tailored to submitted inputs — not guaranteed outcomes.",
            "missing_data": "Live competitor profiles and actual reach/CTR/enquiry metrics are not invented.",
        },
        business_overview=overview,
        target_audience_analysis=audience_section,
        market_analysis=market_section,
        budget_analysis=budget_section,
        campaign_goal_analysis=goal_section,
        identified_problems=problems,
        recommendations=recommendations,
        suggested_strategy=strategy_section,
        analytics_handoff=analytics_handoff,
    )
