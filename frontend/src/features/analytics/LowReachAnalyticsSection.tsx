import { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  BarChart3,
  Lightbulb,
  RefreshCw,
  SlidersHorizontal,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { CHART_THEME, CustomTooltip } from '@/components/charts';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  DataTable,
  Skeleton,
  type DataTableColumn,
} from '@/components/ui';
import { marketmindApi } from '@/services/api';
import type {
  LowReachAnalyticsResponse,
  LowReachMetricsInput,
  MetricComparisonItem,
  ReachKpiStatus,
} from '@/types';

const STATUS_BADGE: Record<ReachKpiStatus, { label: string; variant: 'warning' | 'emerald' | 'violet' }> = {
  LOW: { label: 'Low', variant: 'warning' },
  WARNING: { label: 'Below Target', variant: 'warning' },
  ON_TRACK: { label: 'On Track', variant: 'emerald' },
};

const DEFAULT_EDITABLE_INPUT: LowReachMetricsInput = {
  business_name: 'Hari T-Shirt Store',
  industry: 'Fashion & Apparel',
  location: 'Coimbatore, Tamil Nadu',
  products: "Men's T-shirts, printed T-shirts, casual wear and combo offers",
  target_audience: 'College students and working professionals',
  campaign_duration_days: 30,
  total_target_audience_count: 10000,
  unique_audience_reached: 3500,
  target_reach_pct: 80,
  impressions: 10000,
  target_impressions: 25000,
  clicks: 250,
  target_clicks: 1000,
  target_ctr_pct: 4,
  customer_enquiries: 40,
  target_enquiries: 200,
  budget_spent: 3000,
  total_budget: 10000,
  instagram_budget_share_pct: 50,
  facebook_budget_share_pct: 50,
  use_llm: true,
};

const comparisonColumns: readonly DataTableColumn<MetricComparisonItem>[] = [
  {
    key: 'metric',
    header: 'Metric',
    render: (r) => <span className="font-medium text-text-primary">{r.metric_name}</span>,
  },
  {
    key: 'before',
    header: 'Before Optimization (Simulated)',
    numeric: true,
    render: (r) => <span className="font-mono text-text-secondary">{r.before_display}</span>,
  },
  {
    key: 'after',
    header: 'After Optimization (Projected)',
    numeric: true,
    render: (r) => (
      <span className="font-mono font-semibold text-cobalt">{r.after_projected_display}</span>
    ),
  },
  {
    key: 'target',
    header: 'Target',
    numeric: true,
    render: (r) => <span className="font-mono text-text-secondary">{r.target_display}</span>,
  },
  {
    key: 'delta',
    header: 'Projected Change',
    numeric: true,
    render: (r) => <span className="font-mono text-xs text-emerald">{r.delta_display}</span>,
  },
  {
    key: 'status',
    header: 'Status',
    render: (r) => (
      <Badge variant={STATUS_BADGE[r.status].variant}>{STATUS_BADGE[r.status].label}</Badge>
    ),
  },
];

interface LowReachAnalyticsSectionProps {
  compactHeader?: boolean;
}

const BRIEF_STORAGE_KEY = 'marketmind:campaign_brief_draft_v1';
const ANALYTICS_STORAGE_KEY = 'marketmind:low_reach_analytics_v1';

function readActiveBriefId(): string | null {
  try {
    const raw = window.localStorage.getItem(BRIEF_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as { briefId?: unknown };
    return typeof parsed.briefId === 'string' ? parsed.briefId : null;
  } catch {
    return null;
  }
}

function readCachedAnalytics(): LowReachAnalyticsResponse | null {
  try {
    const raw = window.localStorage.getItem(ANALYTICS_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as LowReachAnalyticsResponse) : null;
  } catch {
    return null;
  }
}

function writeCachedAnalytics(data: LowReachAnalyticsResponse): void {
  try {
    window.localStorage.setItem(ANALYTICS_STORAGE_KEY, JSON.stringify(data));
  } catch {
    // Ignore storage quota errors
  }
}

export function LowReachAnalyticsSection({ compactHeader = false }: LowReachAnalyticsSectionProps) {
  const cached = readCachedAnalytics();
  const [data, setData] = useState<LowReachAnalyticsResponse | null>(cached);
  const [isLoading, setIsLoading] = useState(cached === null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showEditor, setShowEditor] = useState(false);
  const [draft, setDraft] = useState<LowReachMetricsInput>(DEFAULT_EDITABLE_INPUT);

  const applySampleResponse = useCallback((response: LowReachAnalyticsResponse) => {
    setData(response);
    writeCachedAnalytics(response);
    setDraft({
      ...DEFAULT_EDITABLE_INPUT,
      unique_audience_reached: Number(response.metrics.unique_audience_reached ?? 3500),
      total_target_audience_count: Number(response.metrics.total_target_audience_count ?? 10000),
      impressions: Number(response.metrics.impressions ?? 10000),
      clicks: Number(response.metrics.clicks ?? 250),
      customer_enquiries: Number(response.metrics.customer_enquiries ?? 40),
      budget_spent: Number(response.metrics.budget_spent ?? 3000),
      total_budget: Number(response.metrics.total_budget ?? 10000),
    });
  }, []);

  const loadSample = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await marketmindApi.getLowReachSample();
      applySampleResponse(response);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to load the simulated low-reach analytics scenario.',
      );
    } finally {
      setIsLoading(false);
    }
  }, [applySampleResponse]);

  useEffect(() => {
    const controller = new AbortController();
    async function fetchInitial() {
      try {
        const response = await marketmindApi.getLatestAnalytics(controller.signal);
        if (!controller.signal.aborted) {
          applySampleResponse(response);
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load persisted analytics results.',
          );
        }
      } finally {
        if (!controller.signal.aborted) {
          setIsLoading(false);
        }
      }
    }
    void fetchInitial();
    return () => controller.abort();
  }, [applySampleResponse]);

  async function handleRecalculate(e: React.FormEvent) {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);
    try {
      const activeBriefId = readActiveBriefId();
      const response = await marketmindApi.analyzeLowReachMetrics(draft, activeBriefId);
      setData(response);
      writeCachedAnalytics(response);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Failed to analyze metrics. Please check your input values.',
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  function updateNumberField(field: keyof LowReachMetricsInput, value: string) {
    const parsed = Number(value);
    if (!Number.isNaN(parsed)) {
      setDraft((prev) => ({ ...prev, [field]: parsed }));
    }
  }

  if (isLoading) {
    return (
      <div className="flex flex-col gap-4">
        <Skeleton className="h-14" />
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 8 }).map((_, idx) => (
            <Skeleton key={idx} className="h-32" />
          ))}
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }

  if (error && !data) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Unable to load Low-Reach Analytics</CardTitle>
          <CardDescription>{error}</CardDescription>
        </CardHeader>
        <CardContent>
          <Button variant="secondary" size="sm" onClick={() => void loadSample()}>
            Retry
          </Button>
        </CardContent>
      </Card>
    );
  }

  if (!data) {
    return null;
  }

  const pctChartData = [
    {
      name: 'Audience Reach %',
      Current: Number(data.metrics.audience_reach_pct ?? 0),
      Projected: Number(data.comparison.find((c) => c.metric_name === 'Audience Reach')?.after_projected_value ?? 0),
      Target: Number(draft.target_reach_pct),
    },
    {
      name: 'CTR %',
      Current: Number(data.metrics.ctr_pct ?? 0),
      Projected: Number(data.comparison.find((c) => c.metric_name === 'CTR')?.after_projected_value ?? 0),
      Target: Number(draft.target_ctr_pct),
    },
    {
      name: 'Enquiry Progress %',
      Current: Number(data.metrics.conversion_progress_pct ?? 0),
      Projected: Number(
        (
          (Number(
            data.comparison.find((c) => c.metric_name === 'Customer Enquiries')
              ?.after_projected_value ?? 0,
          ) /
            Math.max(draft.target_enquiries, 1)) *
          100
        ).toFixed(1),
      ),
      Target: 100,
    },
  ];

  const volumeChartData = [
    {
      name: 'Impressions',
      Current: Number(data.metrics.impressions ?? 0),
      Projected: Number(data.comparison.find((c) => c.metric_name === 'Impressions')?.after_projected_value ?? 0),
      Target: Number(draft.target_impressions),
    },
    {
      name: 'Clicks',
      Current: Number(data.metrics.clicks ?? 0),
      Projected: Number(data.comparison.find((c) => c.metric_name === 'Clicks')?.after_projected_value ?? 0),
      Target: Number(draft.target_clicks),
    },
    {
      name: 'Enquiries',
      Current: Number(data.metrics.customer_enquiries ?? 0),
      Projected: Number(data.comparison.find((c) => c.metric_name === 'Customer Enquiries')?.after_projected_value ?? 0),
      Target: Number(draft.target_enquiries),
    },
  ];

  return (
    <div className="flex flex-col gap-6">
      {/* Prominent Simulated Data Warning Banner */}
      <div
        role="alert"
        className="flex flex-wrap items-start justify-between gap-3 rounded-[6px] border border-amber-500/45 bg-amber-500/10 px-4 py-3 text-sm text-text-primary"
      >
        <div className="flex items-start gap-2.5">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-500" aria-hidden="true" />
          <div className="flex flex-col gap-0.5">
            <strong className="tracking-wide">{data.data_label}</strong>
            <span className="text-xs text-text-secondary">
              {data.business_profile.business_name} · {data.business_profile.industry} ·{' '}
              {data.business_profile.location} · Budget ₹
              {Number(data.business_profile.total_budget).toLocaleString('en-IN')} ·{' '}
              {data.business_profile.campaign_goal}
            </span>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            leftIcon={<SlidersHorizontal className="h-3.5 w-3.5" />}
            onClick={() => setShowEditor((prev) => !prev)}
          >
            {showEditor ? 'Hide Metric Inputs' : 'Edit Metrics'}
          </Button>
          <Button
            variant="ghost"
            size="sm"
            leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
            onClick={() => void loadSample()}
          >
            Reset Sample
          </Button>
        </div>
      </div>

      {/* Inline error message when re-submitting invalid metrics */}
      {error && (
        <div className="rounded-[6px] border border-rose-500/45 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-400">
          {error}
        </div>
      )}

      {/* Interactive metric override editor */}
      {showEditor && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Simulate Different Campaign Metrics</CardTitle>
            <CardDescription>
              Adjust the numbers below to verify how the Analytics &amp; Optimization Agent
              recalculates KPIs and adapts its recommendations dynamically.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleRecalculate(e)} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <label className="flex flex-col gap-1 text-xs text-text-secondary">
                Unique Audience Reached
                <input
                  type="number"
                  min={0}
                  max={draft.total_target_audience_count}
                  value={draft.unique_audience_reached}
                  onChange={(e) => updateNumberField('unique_audience_reached', e.target.value)}
                  className="rounded-[4px] border border-deep-blue bg-canvas px-3 py-2 font-mono text-sm text-text-primary"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs text-text-secondary">
                Total Target Audience Pool
                <input
                  type="number"
                  min={1}
                  value={draft.total_target_audience_count}
                  onChange={(e) => updateNumberField('total_target_audience_count', e.target.value)}
                  className="rounded-[4px] border border-deep-blue bg-canvas px-3 py-2 font-mono text-sm text-text-primary"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs text-text-secondary">
                Impressions
                <input
                  type="number"
                  min={0}
                  value={draft.impressions}
                  onChange={(e) => updateNumberField('impressions', e.target.value)}
                  className="rounded-[4px] border border-deep-blue bg-canvas px-3 py-2 font-mono text-sm text-text-primary"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs text-text-secondary">
                Clicks
                <input
                  type="number"
                  min={0}
                  value={draft.clicks}
                  onChange={(e) => updateNumberField('clicks', e.target.value)}
                  className="rounded-[4px] border border-deep-blue bg-canvas px-3 py-2 font-mono text-sm text-text-primary"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs text-text-secondary">
                Customer Enquiries
                <input
                  type="number"
                  min={0}
                  value={draft.customer_enquiries}
                  onChange={(e) => updateNumberField('customer_enquiries', e.target.value)}
                  className="rounded-[4px] border border-deep-blue bg-canvas px-3 py-2 font-mono text-sm text-text-primary"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs text-text-secondary">
                Budget Spent (₹)
                <input
                  type="number"
                  min={0}
                  value={draft.budget_spent}
                  onChange={(e) => updateNumberField('budget_spent', e.target.value)}
                  className="rounded-[4px] border border-deep-blue bg-canvas px-3 py-2 font-mono text-sm text-text-primary"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs text-text-secondary">
                Instagram Share (%)
                <input
                  type="number"
                  min={0}
                  max={100}
                  value={draft.instagram_budget_share_pct}
                  onChange={(e) => {
                    const ig = Math.max(0, Math.min(100, Number(e.target.value) || 0));
                    setDraft((prev) => ({
                      ...prev,
                      instagram_budget_share_pct: ig,
                      facebook_budget_share_pct: Math.max(0, 100 - ig),
                    }));
                  }}
                  className="rounded-[4px] border border-deep-blue bg-canvas px-3 py-2 font-mono text-sm text-text-primary"
                />
              </label>
              <div className="flex items-end">
                <Button type="submit" variant="primary" size="sm" disabled={isSubmitting} className="w-full">
                  {isSubmitting ? 'Analyzing...' : 'Re-run Optimization Agent'}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Business context header (skipped on compact OptimizationPage view) */}
      {!compactHeader && (
        <section className="flex flex-col gap-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-display text-lg font-semibold text-text-primary">
                Target Audience Reach KPIs
              </h2>
              <p className="text-xs text-text-secondary">
                Audience: {data.business_profile.target_audience} · Products:{' '}
                {data.business_profile.products}
              </p>
            </div>
            <Badge variant="warning">
              {data.low_reach_detected ? 'Low Target Audience Reach Detected' : 'Reach On Track'}
            </Badge>
          </div>

          {/* 8 KPI Cards with Progress Bars & Warning Indicators */}
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {data.kpis.map((kpi) => {
              const isLow = kpi.status === 'LOW' || kpi.status === 'WARNING';
              return (
                <Card
                  key={kpi.kpi_key}
                  className={isLow ? 'border-amber-500/45' : 'border-emerald/35'}
                >
                  <CardHeader className="pb-2">
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-xs font-medium text-text-secondary">{kpi.label}</span>
                      <Badge variant={STATUS_BADGE[kpi.status].variant}>
                        {STATUS_BADGE[kpi.status].label}
                      </Badge>
                    </div>
                    <p className="mt-1 font-mono text-2xl font-semibold text-text-primary">
                      {kpi.current_display}
                    </p>
                    <p className="text-[11px] text-text-secondary">Target: {kpi.target_display}</p>
                  </CardHeader>
                  <CardContent className="pt-0">
                    <div className="h-2 w-full overflow-hidden rounded-full bg-surface-elevated">
                      <div
                        className={`h-full rounded-full transition-all duration-300 ${
                          isLow ? 'bg-amber-500' : 'bg-emerald'
                        }`}
                        style={{ width: `${Math.min(Math.max(kpi.progress_pct, 0), 100)}%` }}
                      />
                    </div>
                    <div className="mt-1.5 flex items-center justify-between text-[11px] text-text-secondary">
                      <span>{kpi.progress_pct.toFixed(1)}% of target</span>
                      {isLow && (
                        <span className="inline-flex items-center gap-1 text-amber-500">
                          <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                          Needs focus
                        </span>
                      )}
                    </div>
                    <p className="mt-1.5 text-[11px] text-text-secondary/90">{kpi.note}</p>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </section>
      )}

      {/* Detected Issues Summary */}
      {data.detected_issues.length > 0 && (
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-500" aria-hidden="true" />
              <CardTitle className="text-base">
                Detected Performance Bottlenecks ({data.detected_issues.length})
              </CardTitle>
            </div>
            <CardDescription>
              Automatically flagged by the Analytics &amp; Optimization Agent from current metrics.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="grid gap-2 sm:grid-cols-2">
              {data.detected_issues.map((issue) => (
                <li
                  key={issue}
                  className="rounded-[4px] border border-amber-500/30 bg-amber-500/5 px-3 py-2 text-xs text-text-primary"
                >
                  {issue}
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}

      {/* Charts: Current vs Projected vs Target */}
      {!compactHeader && (
        <section className="grid gap-5 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <BarChart3 className="h-4 w-4 text-cobalt" aria-hidden="true" />
                  <CardTitle className="text-base">Rate &amp; Reach Comparison (%)</CardTitle>
                </div>
                <Badge variant="violet">SIMULATED</Badge>
              </div>
              <CardDescription>
                Current simulated rates vs. projected after-optimization vs. target.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64 w-full min-w-0">
                <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                  <BarChart data={pctChartData} margin={{ top: 8, right: 12, left: 0, bottom: 8 }}>
                    <CartesianGrid stroke={CHART_THEME.colors.grid} strokeDasharray="3 3" />
                    <XAxis
                      dataKey="name"
                      stroke={CHART_THEME.colors.axisText}
                      tick={{ fill: CHART_THEME.colors.axisText, fontSize: 11.5 }}
                    />
                    <YAxis
                      stroke={CHART_THEME.colors.axisText}
                      tick={{ fill: CHART_THEME.colors.axisText, fontSize: 11.5 }}
                    />
                    <Tooltip content={<CustomTooltip />} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="Current" fill="#d97706" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Projected" fill={CHART_THEME.colors.primary} radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Target" fill={CHART_THEME.colors.secondary} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <TrendingUp className="h-4 w-4 text-cobalt" aria-hidden="true" />
                  <CardTitle className="text-base">Instagram vs. Facebook Budget Split (₹)</CardTitle>
                </div>
                <Badge variant="violet">Reallocation Plan</Badge>
              </div>
              <CardDescription>
                Current even split vs. simulated recommendation to focus on Instagram discovery.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64 w-full min-w-0">
                <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                  <BarChart
                    data={data.channel_budget_allocation}
                    margin={{ top: 8, right: 12, left: 0, bottom: 8 }}
                  >
                    <CartesianGrid stroke={CHART_THEME.colors.grid} strokeDasharray="3 3" />
                    <XAxis
                      dataKey="channel"
                      stroke={CHART_THEME.colors.axisText}
                      tick={{ fill: CHART_THEME.colors.axisText, fontSize: 12 }}
                    />
                    <YAxis
                      stroke={CHART_THEME.colors.axisText}
                      tick={{ fill: CHART_THEME.colors.axisText, fontSize: 11.5 }}
                    />
                    <Tooltip content={<CustomTooltip valuePrefix="₹" />} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar
                      dataKey="current_amount_inr"
                      name="Current Split (₹)"
                      fill="#d97706"
                      radius={[4, 4, 0, 0]}
                    />
                    <Bar
                      dataKey="projected_amount_inr"
                      name="Recommended Split (₹)"
                      fill={CHART_THEME.colors.primary}
                      radius={[4, 4, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        </section>
      )}

      {/* AI Optimization Recommendations */}
      <section className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Lightbulb className="h-5 w-5 text-cobalt" aria-hidden="true" />
            <h2 className="font-display text-lg font-semibold text-text-primary">
              AI Optimization Recommendations
            </h2>
          </div>
          <Badge variant={data.recommendation_source === 'LLM' ? 'emerald' : 'violet'}>
            {data.recommendation_source_label}
          </Badge>
        </div>

        <div className="grid gap-4 lg:grid-cols-2">
          {data.recommendations.map((rec, idx) => (
            <Card key={rec.id} variant="navy">
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-[4px] bg-surface-elevated font-mono text-xs font-semibold text-cobalt">
                      {idx + 1}
                    </span>
                    <CardTitle className="text-sm font-semibold">{rec.title}</CardTitle>
                  </div>
                  <Badge variant={rec.priority === 'HIGH' ? 'warning' : 'violet'}>
                    {rec.priority}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="flex flex-col gap-2.5 text-xs">
                <div>
                  <span className="font-semibold text-amber-500">Detected Problem: </span>
                  <span className="text-text-primary">{rec.detected_problem}</span>
                </div>
                <div>
                  <span className="font-semibold text-cobalt">Suggested Improvement: </span>
                  <span className="text-text-primary">{rec.suggested_improvement}</span>
                </div>
                <div>
                  <span className="font-semibold text-text-secondary">Reason: </span>
                  <span className="text-text-secondary">{rec.reason}</span>
                </div>
                <div className="rounded-[4px] border border-deep-blue bg-surface px-3 py-2">
                  <span className="font-semibold text-emerald">Expected Impact (Estimate): </span>
                  <span className="text-text-primary">{rec.expected_impact}</span>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      {/* Before vs After Optimization Comparison */}
      <section className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-display text-lg font-semibold text-text-primary">
            Before Optimization vs. After Optimization
          </h2>
          <Badge variant="warning">{data.projection_label}</Badge>
        </div>

        <DataTable
          caption="Simulated Before vs After Optimization comparison"
          columns={comparisonColumns}
          data={data.comparison}
          getRowKey={(r) => r.metric_name}
        />

        {!compactHeader && (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Volume Projection Chart</CardTitle>
              <CardDescription>{data.projection_label}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-60 w-full min-w-0">
                <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                  <BarChart
                    data={volumeChartData}
                    margin={{ top: 8, right: 12, left: 0, bottom: 8 }}
                  >
                    <CartesianGrid stroke={CHART_THEME.colors.grid} strokeDasharray="3 3" />
                    <XAxis
                      dataKey="name"
                      stroke={CHART_THEME.colors.axisText}
                      tick={{ fill: CHART_THEME.colors.axisText, fontSize: 12 }}
                    />
                    <YAxis
                      stroke={CHART_THEME.colors.axisText}
                      tick={{ fill: CHART_THEME.colors.axisText, fontSize: 11.5 }}
                    />
                    <Tooltip content={<CustomTooltip />} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="Current" fill="#d97706" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Projected" fill={CHART_THEME.colors.primary} radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Target" fill={CHART_THEME.colors.secondary} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        )}

        <p className="text-xs text-text-secondary">{data.disclaimer}</p>
      </section>
    </div>
  );
}
