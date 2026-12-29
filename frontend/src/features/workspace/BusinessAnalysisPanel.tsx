import {
  Activity,
  AlertTriangle,
  BarChart3,
  Building2,
  Compass,
  Info,
  Lightbulb,
  Target,
  TrendingUp,
  Users,
  Wallet,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { CHART_THEME, CustomTooltip } from '@/components/charts';
import {
  Badge,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Skeleton,
} from '@/components/ui';
import type { BusinessAnalysisResponse } from '@/types';

interface BusinessAnalysisPanelProps {
  analysis: BusinessAnalysisResponse | null;
  isLoading: boolean;
  error: string | null;
}

const AUDIENCE_STATUS_BADGE: Record<
  BusinessAnalysisResponse['target_audience_analysis']['clarity_status'],
  { label: string; variant: 'emerald' | 'warning' }
> = {
  CLEAR: { label: 'Clearly Defined', variant: 'emerald' },
  NEEDS_REFINEMENT: { label: 'Needs Refinement', variant: 'warning' },
  TOO_BROAD: { label: 'Too Broad', variant: 'warning' },
};

const BUDGET_STATUS_BADGE: Record<
  BusinessAnalysisResponse['budget_analysis']['assessment_status'],
  { label: string; variant: 'emerald' | 'warning' }
> = {
  REASONABLE: { label: 'Reasonable', variant: 'emerald' },
  TIGHT: { label: 'Tight', variant: 'warning' },
  VERY_TIGHT: { label: 'Very Tight', variant: 'warning' },
};

const GOAL_STATUS_BADGE: Record<
  BusinessAnalysisResponse['campaign_goal_analysis']['feasibility_status'],
  { label: string; variant: 'emerald' | 'warning' }
> = {
  REALISTIC: { label: 'Realistic', variant: 'emerald' },
  CHALLENGING: { label: 'Challenging', variant: 'warning' },
  AMBITIOUS: { label: 'Ambitious', variant: 'warning' },
};

export function BusinessAnalysisPanel({ analysis, isLoading, error }: BusinessAnalysisPanelProps) {
  if (isLoading) {
    return (
      <section className="flex flex-col gap-4" aria-label="Analyzing Campaign Brief">
        <Skeleton className="h-14" />
        <div className="grid gap-4 lg:grid-cols-2">
          <Skeleton className="h-48" />
          <Skeleton className="h-48" />
          <Skeleton className="h-56" />
          <Skeleton className="h-56" />
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-amber-500" aria-hidden="true" />
            <CardTitle className="text-base">Automatic Business Analysis unavailable</CardTitle>
          </div>
          <CardDescription>{error}</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (!analysis) {
    return null;
  }

  const audienceBadge = AUDIENCE_STATUS_BADGE[analysis.target_audience_analysis.clarity_status];
  const budgetBadge = BUDGET_STATUS_BADGE[analysis.budget_analysis.assessment_status];
  const goalBadge = GOAL_STATUS_BADGE[analysis.campaign_goal_analysis.feasibility_status];

  return (
    <section
      className="flex flex-col gap-5"
      aria-label="Automatic Business Analysis"
    >
      {/* Header & Honest Source Banner */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-[6px] border border-cobalt/40 bg-surface px-4 py-3">
        <div className="flex flex-col gap-0.5">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="font-display text-lg font-semibold text-text-primary">
              Automatic Business Analysis
            </h2>
            <Badge variant={analysis.analysis_source === 'LLM' ? 'emerald' : 'violet'}>
              {analysis.analysis_source_label}
            </Badge>
          </div>
          <p className="text-xs text-text-secondary">
            Generated directly from your submitted Campaign Brief for{' '}
            <strong className="text-text-primary">
              {analysis.business_overview.business_name}
            </strong>
            . Verified inputs, heuristic assumptions, and missing live data are clearly separated.
          </p>
        </div>
      </div>

      {/* 1. Business Overview & 2. Target Audience Analysis */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Building2 className="h-4 w-4 text-cobalt" aria-hidden="true" />
                <CardTitle className="text-base">1. Business Overview</CardTitle>
              </div>
              <Badge variant="neutral">{analysis.business_overview.data_label}</Badge>
            </div>
          </CardHeader>
          <CardContent className="grid gap-2.5 text-xs sm:grid-cols-2">
            <div>
              <span className="text-text-secondary">Business Type / Industry</span>
              <p className="mt-0.5 font-medium text-text-primary">
                {analysis.business_overview.business_type}
              </p>
            </div>
            <div>
              <span className="text-text-secondary">Location</span>
              <p className="mt-0.5 font-medium text-text-primary">
                {analysis.business_overview.location}
              </p>
            </div>
            <div className="sm:col-span-2">
              <span className="text-text-secondary">Products or Services</span>
              <p className="mt-0.5 font-medium text-text-primary">
                {analysis.business_overview.products_or_services}
              </p>
            </div>
            <div>
              <span className="text-text-secondary">Target Customers</span>
              <p className="mt-0.5 font-medium text-text-primary">
                {analysis.business_overview.target_customers}
              </p>
            </div>
            <div>
              <span className="text-text-secondary">Campaign Objective</span>
              <p className="mt-0.5 font-medium text-text-primary">
                {analysis.business_overview.campaign_objective}
              </p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Users className="h-4 w-4 text-cobalt" aria-hidden="true" />
                <CardTitle className="text-base">2. Target Audience Analysis</CardTitle>
              </div>
              <Badge variant={audienceBadge.variant}>{audienceBadge.label}</Badge>
            </div>
            <CardDescription>{analysis.target_audience_analysis.suitability_assessment}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3 text-xs">
            {analysis.target_audience_analysis.missing_details.length > 0 && (
              <div>
                <span className="font-semibold text-amber-500">Missing Audience Details:</span>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-text-secondary">
                  {analysis.target_audience_analysis.missing_details.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            )}
            <div>
              <span className="font-semibold text-text-primary">Suggested Segments (Assumptions):</span>
              <ul className="mt-1 list-disc space-y-1 pl-4 text-text-secondary">
                {analysis.target_audience_analysis.suggested_segments.map((seg) => (
                  <li key={seg}>{seg}</li>
                ))}
              </ul>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* 3. Market Analysis */}
      <Card>
        <CardHeader className="pb-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-cobalt" aria-hidden="true" />
              <CardTitle className="text-base">3. Market &amp; Competition Analysis</CardTitle>
            </div>
            <Badge variant="violet">Unverified Baseline</Badge>
          </div>
          <CardDescription>{analysis.market_analysis.provenance_note}</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-4 text-xs md:grid-cols-3">
          <div>
            <span className="font-semibold text-text-primary">Relevant Market Trends</span>
            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-text-secondary">
              {analysis.market_analysis.market_trends.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
          </div>
          <div>
            <span className="font-semibold text-text-primary">Market Opportunities</span>
            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-text-secondary">
              {analysis.market_analysis.opportunities.map((o) => (
                <li key={o}>{o}</li>
              ))}
            </ul>
          </div>
          <div>
            <span className="font-semibold text-amber-500">Missing / Unverified Data</span>
            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-text-secondary">
              {analysis.market_analysis.missing_information.map((m) => (
                <li key={m}>{m}</li>
              ))}
            </ul>
          </div>
        </CardContent>
      </Card>

      {/* 4. Budget Analysis & 5. Campaign Goal Analysis */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Wallet className="h-4 w-4 text-cobalt" aria-hidden="true" />
                <CardTitle className="text-base">4. Budget Analysis</CardTitle>
              </div>
              <Badge variant={budgetBadge.variant}>{budgetBadge.label}</Badge>
            </div>
            <CardDescription>{analysis.budget_analysis.assessment_note}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            <div className="grid grid-cols-3 gap-2 text-xs">
              <div className="rounded-[4px] border border-deep-blue bg-canvas/60 p-2.5">
                <span className="text-text-secondary">Total Budget</span>
                <p className="mt-1 font-mono text-sm font-semibold text-text-primary">
                  ₹{analysis.budget_analysis.total_budget.toLocaleString('en-IN')}
                </p>
              </div>
              <div className="rounded-[4px] border border-deep-blue bg-canvas/60 p-2.5">
                <span className="text-text-secondary">Daily Budget</span>
                <p className="mt-1 font-mono text-sm font-semibold text-cobalt">
                  ₹{analysis.budget_analysis.daily_budget.toLocaleString('en-IN')}
                </p>
              </div>
              <div className="rounded-[4px] border border-deep-blue bg-canvas/60 p-2.5">
                <span className="text-text-secondary">Implied / Target</span>
                <p className="mt-1 font-mono text-sm font-semibold text-text-primary">
                  ₹{analysis.budget_analysis.cost_per_target_conversion.toLocaleString('en-IN')}
                </p>
              </div>
            </div>

            <div className="h-44 w-full min-w-0">
              <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                <BarChart
                  data={analysis.budget_analysis.channel_split}
                  layout="vertical"
                  margin={{ top: 4, right: 16, left: 4, bottom: 4 }}
                >
                  <CartesianGrid stroke={CHART_THEME.colors.grid} strokeDasharray="3 3" />
                  <XAxis
                    type="number"
                    stroke={CHART_THEME.colors.axisText}
                    tick={{ fill: CHART_THEME.colors.axisText, fontSize: 11 }}
                  />
                  <YAxis
                    type="category"
                    dataKey="channel"
                    width={132}
                    stroke={CHART_THEME.colors.axisText}
                    tick={{ fill: CHART_THEME.colors.axisText, fontSize: 10.5 }}
                  />
                  <Tooltip content={<CustomTooltip valuePrefix="₹" />} />
                  <Bar
                    dataKey="amount_inr"
                    name="Suggested Budget"
                    fill={CHART_THEME.colors.primary}
                    radius={[0, 4, 4, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <p className="text-xs text-text-secondary">
              <strong>Allocation Rationale:</strong> {analysis.budget_analysis.allocation_rationale}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Target className="h-4 w-4 text-cobalt" aria-hidden="true" />
                <CardTitle className="text-base">5. Campaign Goal Analysis</CardTitle>
              </div>
              <Badge variant={goalBadge.variant}>{goalBadge.label}</Badge>
            </div>
            <CardDescription>{analysis.campaign_goal_analysis.assessment_note}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3 text-xs">
            <div className="grid grid-cols-3 gap-2">
              <div className="rounded-[4px] border border-deep-blue bg-canvas/60 p-2.5">
                <span className="text-text-secondary">Target Goal</span>
                <p className="mt-1 font-mono text-sm font-semibold text-text-primary">
                  {analysis.campaign_goal_analysis.target_conversions.toLocaleString('en-IN')}
                </p>
              </div>
              <div className="rounded-[4px] border border-deep-blue bg-canvas/60 p-2.5">
                <span className="text-text-secondary">Duration</span>
                <p className="mt-1 font-mono text-sm font-semibold text-text-primary">
                  {analysis.campaign_goal_analysis.campaign_duration_days} days
                </p>
              </div>
              <div className="rounded-[4px] border border-deep-blue bg-canvas/60 p-2.5">
                <span className="text-text-secondary">Req. / Day</span>
                <p className="mt-1 font-mono text-sm font-semibold text-cobalt">
                  {analysis.campaign_goal_analysis.required_conversions_per_day.toFixed(2)}
                </p>
              </div>
            </div>

            <div>
              <span className="font-semibold text-amber-500">Missing Performance Assumptions:</span>
              <ul className="mt-1 list-disc space-y-1 pl-4 text-text-secondary">
                {analysis.campaign_goal_analysis.missing_assumptions.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
            <div>
              <span className="font-semibold text-text-primary">Potential Challenges:</span>
              <ul className="mt-1 list-disc space-y-1 pl-4 text-text-secondary">
                {analysis.campaign_goal_analysis.potential_challenges.map((ch) => (
                  <li key={ch}>{ch}</li>
                ))}
              </ul>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* 6. Identified Marketing Problems */}
      <Card>
        <CardHeader className="pb-2">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-amber-500" aria-hidden="true" />
            <CardTitle className="text-base">
              6. Identified Marketing Problems ({analysis.identified_problems.length})
            </CardTitle>
          </div>
          <CardDescription>
            Only risks triggered by your submitted Campaign Brief are shown below.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {analysis.identified_problems.length === 0 ? (
            <p className="text-xs text-emerald">
              No major structural problems detected from the submitted brief inputs.
            </p>
          ) : (
            <div className="grid gap-3 md:grid-cols-2">
              {analysis.identified_problems.map((problem) => (
                <div
                  key={problem.code}
                  className="flex flex-col gap-1 rounded-[5px] border border-amber-500/35 bg-amber-500/5 p-3 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-text-primary">{problem.title}</span>
                    <Badge variant={problem.severity === 'HIGH' ? 'warning' : 'neutral'}>
                      {problem.severity}
                    </Badge>
                  </div>
                  <p className="text-text-secondary">{problem.detail}</p>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* 7. AI Recommendations */}
      <section className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Lightbulb className="h-4 w-4 text-cobalt" aria-hidden="true" />
            <h3 className="font-display text-base font-semibold text-text-primary">
              7. AI Recommendations
            </h3>
          </div>
          <Badge variant="violet">{analysis.analysis_source_label}</Badge>
        </div>
        <div className="grid gap-3 lg:grid-cols-2">
          {analysis.recommendations.map((rec, idx) => (
            <Card key={rec.id} variant="navy">
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-[3px] bg-surface-elevated font-mono text-[11px] font-semibold text-cobalt">
                      {idx + 1}
                    </span>
                    <CardTitle className="text-sm font-semibold">{rec.title}</CardTitle>
                  </div>
                  <Badge variant={rec.priority === 'HIGH' ? 'warning' : 'violet'}>
                    {rec.category}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="flex flex-col gap-2 text-xs">
                <p className="text-text-primary">{rec.recommendation}</p>
                <div className="rounded-[4px] border border-deep-blue bg-surface px-3 py-2 text-text-secondary">
                  <strong className="text-cobalt">Why: </strong>
                  {rec.why}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      {/* 8. Suggested Campaign Strategy + Analytics Handoff */}
      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader className="pb-2">
            <div className="flex items-center gap-2">
              <Compass className="h-4 w-4 text-cobalt" aria-hidden="true" />
              <CardTitle className="text-base">8. Suggested Campaign Strategy</CardTitle>
            </div>
            <CardDescription>{analysis.suggested_strategy.summary}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3 text-xs">
            <div className="flex flex-wrap gap-1.5">
              {analysis.suggested_strategy.recommended_platforms.map((p) => (
                <Badge key={p} variant="violet">
                  {p}
                </Badge>
              ))}
            </div>
            <div className="grid gap-2.5 sm:grid-cols-3">
              {analysis.suggested_strategy.phases.map((phase) => (
                <div
                  key={phase.days}
                  className="rounded-[4px] border border-deep-blue bg-canvas/60 p-3"
                >
                  <span className="font-mono text-[11px] text-cobalt">{phase.days}</span>
                  <p className="mt-0.5 font-semibold text-text-primary">{phase.focus}</p>
                  <p className="mt-1 text-text-secondary">{phase.content}</p>
                </div>
              ))}
            </div>
            <div className="flex flex-wrap items-center gap-1.5 pt-1">
              <BarChart3 className="h-3.5 w-3.5 text-text-secondary" aria-hidden="true" />
              <span className="font-medium text-text-secondary">Primary KPIs:</span>
              {analysis.suggested_strategy.primary_kpis_to_track.map((k) => (
                <Badge key={k} variant="neutral">
                  {k}
                </Badge>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-cobalt" aria-hidden="true" />
              <CardTitle className="text-base">Analytics Agent Handoff</CardTitle>
            </div>
            <CardDescription>{analysis.analytics_handoff.readiness_summary}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-2.5 text-xs">
            <div>
              <span className="font-semibold text-amber-500">Missing Live Performance Data:</span>
              <div className="mt-1 flex flex-wrap gap-1">
                {analysis.analytics_handoff.missing_performance_metrics.map((m) => (
                  <Badge key={m} variant="warning">
                    {m}
                  </Badge>
                ))}
              </div>
            </div>
            <div>
              <span className="font-semibold text-text-primary">Monitoring Thresholds:</span>
              <ul className="mt-1 list-disc space-y-1 pl-4 text-text-secondary">
                {analysis.analytics_handoff.monitoring_thresholds.map((t) => (
                  <li key={t}>{t}</li>
                ))}
              </ul>
            </div>
            <div className="flex items-start gap-1.5 rounded-[4px] border border-deep-blue bg-canvas/50 p-2 text-[11px] text-text-secondary">
              <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cobalt" aria-hidden="true" />
              <span>{analysis.analytics_handoff.note}</span>
            </div>
          </CardContent>
        </Card>
      </div>
    </section>
  );
}
