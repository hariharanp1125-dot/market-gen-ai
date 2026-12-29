import { lazy, Suspense } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  BarChart3,
  Lightbulb,
  Megaphone,
  Plus,
  Sparkles,
  Target,
  Users,
  Wallet,
} from 'lucide-react';
import { useWorkflow } from '@/app/useWorkflow';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Skeleton,
} from '@/components/ui';
import { formatApprovalStatus, formatInrCurrency, formatWorkflowStatus } from '@/lib';

const BudgetAndChannelCharts = lazy(() =>
  import('./components/BudgetAndChannelCharts').then((m) => ({
    default: m.BudgetAndChannelCharts,
  })),
);

function formatShortDate(iso: string): string {
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return '—';
  return parsed.toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });
}

function approvalBadgeVariant(status: string): 'emerald' | 'warning' | 'danger' | 'neutral' {
  if (status === 'APPROVED') return 'emerald';
  if (status === 'REJECTED') return 'danger';
  if (status === 'PENDING' || status === 'REVISION_REQUESTED') return 'warning';
  return 'neutral';
}

export function CommandCenterPage() {
  const { activeRun, runs, isBootstrapping, loadRun } = useWorkflow();

  const totalCampaigns = runs.length;
  const totalPortfolioBudget = runs.reduce((sum, r) => sum + (r.total_budget ?? 0), 0);

  const kpis = activeRun?.analytics_output?.kpis ?? [];
  const conversionsKpi = kpis.find((k) => k.kpi_name === 'Registrations');
  const ctrKpi = kpis.find((k) => k.kpi_name === 'CTR');
  const hasChartData = Boolean(
    activeRun &&
      ((activeRun.strategy_output?.channel_split?.length ?? 0) > 0 ||
        (activeRun.execution_output?.simulated_rows?.length ?? 0) > 0),
  );
  const personas = activeRun?.customer_output?.personas ?? [];
  const recommendations = activeRun?.analytics_output?.optimization_recommendations ?? [];
  const recentRuns = runs.slice(0, 5);
  const topRuns = [...runs].sort((a, b) => b.total_budget - a.total_budget).slice(0, 4);

  return (
    <div className="flex w-full min-w-0 flex-col gap-6">
      {/* Welcome Banner with Marketing-Themed Illustration */}
      <section className="relative overflow-hidden rounded-2xl border border-[#E9E3FA] bg-gradient-to-br from-[#6D28D9] via-[#7C3AED] to-[#8B5CF6] p-6 text-white shadow-[0_10px_28px_rgba(109,40,217,0.18)] sm:p-7">
        <div
          className="pointer-events-none absolute -right-12 -top-12 h-48 w-48 rounded-full bg-white/10 blur-2xl"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute bottom-0 left-1/3 h-32 w-64 rounded-full bg-[#C4B5FD]/20 blur-2xl"
          aria-hidden="true"
        />

        <div className="relative z-10 flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-2xl space-y-2.5">
            <div className="inline-flex items-center gap-1.5 rounded-full border border-white/25 bg-white/15 px-3 py-1 text-[11px] font-semibold text-white backdrop-blur-sm">
              <Sparkles className="h-3 w-3" aria-hidden="true" />
              <span>Multi-Agent GenAI Marketing Platform</span>
            </div>
            <h1 className="font-display text-2xl font-bold tracking-[-0.025em] text-white sm:text-3xl">
              Welcome to MarketMind AI
            </h1>
            <p className="text-sm leading-relaxed text-violet-100 sm:text-[14.5px]">
              Plan, analyze, generate, and optimize marketing campaigns across six coordinated AI
              agents — with honest simulated forecasting, Brand Guard compliance, and persistent
              SQLite storage.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link to="/workspace">
                <button
                  type="button"
                  className="inline-flex h-10 items-center gap-2 rounded-xl bg-white px-5 text-sm font-semibold text-[#6D28D9] shadow-sm transition-all hover:bg-[#F7F4FF] cursor-pointer"
                >
                  <Plus className="h-4 w-4" aria-hidden="true" />
                  <span>Create New Campaign</span>
                </button>
              </Link>
              <Link to="/business-analysis">
                <button
                  type="button"
                  className="inline-flex h-10 items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-4 text-sm font-medium text-white backdrop-blur-sm transition-all hover:bg-white/20 cursor-pointer"
                >
                  <span>View Business Analysis</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </button>
              </Link>
            </div>
          </div>

          {/* Clean Marketing Analytics Vector Illustration */}
          <div className="hidden shrink-0 lg:block" aria-hidden="true">
            <svg
              width="210"
              height="136"
              viewBox="0 0 210 136"
              fill="none"
              xmlns="http://www.w3.org/2000/svg"
              className="drop-shadow-lg"
            >
              <rect x="8" y="10" width="194" height="116" rx="14" fill="rgba(255,255,255,0.16)" stroke="rgba(255,255,255,0.3)" />
              <rect x="24" y="28" width="60" height="8" rx="4" fill="rgba(255,255,255,0.8)" />
              <rect x="24" y="42" width="38" height="6" rx="3" fill="rgba(255,255,255,0.45)" />
              <rect x="24" y="88" width="18" height="22" rx="4" fill="#C4B5FD" />
              <rect x="52" y="72" width="18" height="38" rx="4" fill="#93C5FD" />
              <rect x="80" y="60" width="18" height="50" rx="4" fill="#67E8F9" />
              <rect x="108" y="48" width="18" height="62" rx="4" fill="#FFFFFF" />
              <rect x="136" y="64" width="18" height="46" rx="4" fill="#6EE7B7" />
              <rect x="164" y="36" width="18" height="74" rx="4" fill="#FFFFFF" />
              <path
                d="M33 82L61 65L89 54L117 41L145 56L173 28"
                stroke="#FFFFFF"
                strokeWidth="2.5"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <circle cx="173" cy="28" r="4.5" fill="#10B981" stroke="#FFFFFF" strokeWidth="2" />
            </svg>
          </div>
        </div>
      </section>

      {/* KPI Cards */}
      {isBootstrapping ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <Skeleton className="h-28 rounded-xl" />
          <Skeleton className="h-28 rounded-xl" />
          <Skeleton className="h-28 rounded-xl" />
          <Skeleton className="h-28 rounded-xl" />
        </div>
      ) : (
        <section aria-label="Key metrics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <Card variant="interactive" padding="md">
            <div className="flex items-start justify-between gap-2">
              <div>
                <span className="text-xs font-medium text-text-secondary">Total Campaigns</span>
                <p className="mt-2 font-mono text-2xl font-bold text-text-primary tabular-nums">
                  {totalCampaigns.toLocaleString('en-IN')}
                </p>
                <p className="mt-1 text-xs text-text-muted">Saved in SQLite workspace</p>
              </div>
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#EDE6FF] text-[#6D28D9]">
                <Megaphone className="h-5 w-5" aria-hidden="true" />
              </div>
            </div>
          </Card>

          <Card variant="interactive" padding="md">
            <div className="flex items-start justify-between gap-2">
              <div>
                <span className="text-xs font-medium text-text-secondary">Campaign Budget</span>
                <p className="mt-2 font-mono text-2xl font-bold text-text-primary tabular-nums">
                  {activeRun
                    ? formatInrCurrency(activeRun.total_budget)
                    : totalPortfolioBudget > 0
                      ? formatInrCurrency(totalPortfolioBudget)
                      : '₹0'}
                </p>
                <p className="mt-1 text-xs text-text-muted">
                  {activeRun ? `${activeRun.campaign_duration_days} days active brief` : 'Proposed total'}
                </p>
              </div>
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#DBEAFE] text-[#2563EB]">
                <Wallet className="h-5 w-5" aria-hidden="true" />
              </div>
            </div>
          </Card>

          <Card variant="interactive" padding="md">
            <div className="flex items-start justify-between gap-2">
              <div>
                <span className="text-xs font-medium text-text-secondary">Target Conversions</span>
                <p className="mt-2 font-mono text-2xl font-bold text-text-primary tabular-nums">
                  {activeRun ? activeRun.target_registrations.toLocaleString('en-IN') : '—'}
                </p>
                <p className="mt-1 text-xs text-text-muted">
                  {conversionsKpi ? `Forecast: ${conversionsKpi.value_display}` : 'Set in Campaign Brief'}
                </p>
              </div>
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#CFFAFE] text-[#0891B2]">
                <Target className="h-5 w-5" aria-hidden="true" />
              </div>
            </div>
          </Card>

          <Card variant="interactive" padding="md">
            <div className="flex items-start justify-between gap-2">
              <div>
                <span className="text-xs font-medium text-text-secondary">Campaign Performance</span>
                <p className="mt-2 font-mono text-2xl font-bold text-text-primary tabular-nums">
                  {ctrKpi ? ctrKpi.value_display : activeRun ? 'Forecast' : 'Ready'}
                </p>
                <p className="mt-1 text-xs text-text-muted">
                  {ctrKpi ? 'Simulated CTR estimate' : 'Open Analytics for reach KPIs'}
                </p>
              </div>
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#D1FAE5] text-[#059669]">
                <BarChart3 className="h-5 w-5" aria-hidden="true" />
              </div>
            </div>
          </Card>
        </section>
      )}

      {/* Campaign Performance Overview */}
      {hasChartData ? (
        <section className="flex flex-col gap-3">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <h2 className="font-display text-lg font-semibold text-text-primary">
                Campaign Performance Overview
              </h2>
              <p className="text-xs text-text-secondary">
                Simulated forecast estimates clearly separated from verified live ad results.
              </p>
            </div>
            <Link to="/analytics" className="text-xs font-semibold text-cobalt hover:underline">
              Open full analytics →
            </Link>
          </div>
          <Suspense fallback={<Skeleton className="h-60 rounded-xl" />}>
            <BudgetAndChannelCharts />
          </Suspense>
        </section>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>Ready to launch your first campaign</CardTitle>
            <CardDescription>
              Submit a Campaign Brief to generate automatic Business Analysis, channel strategy,
              ad creatives, and simulated performance analytics.
            </CardDescription>
          </CardHeader>
          <CardContent className="pt-2">
            <Link to="/workspace">
              <Button variant="primary" size="sm" leftIcon={<Plus className="h-4 w-4" />}>
                Create Campaign Brief
              </Button>
            </Link>
          </CardContent>
        </Card>
      )}

      {/* Audience Insights & AI Recommendations */}
      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Users className="h-4 w-4 text-cobalt" aria-hidden="true" />
                <CardTitle className="text-base">Audience Insights</CardTitle>
              </div>
              <Link to="/business-analysis" className="text-xs font-semibold text-cobalt hover:underline">
                Details →
              </Link>
            </div>
            <CardDescription>
              {activeRun?.customer_output?.priority_segment ??
                'Hypothesis personas generated from your active Campaign Brief.'}
            </CardDescription>
          </CardHeader>
          <CardContent>
            {personas.length === 0 ? (
              <p className="text-xs text-text-muted">
                No personas generated yet. Create or run a Campaign Brief to populate audience
                insights.
              </p>
            ) : (
              <div className="grid gap-2.5">
                {personas.slice(0, 3).map((p) => (
                  <div
                    key={p.persona}
                    className="rounded-xl border border-deep-blue bg-canvas/70 p-3 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-text-primary">{p.persona}</span>
                      <Badge variant="violet">{p.age_range}</Badge>
                    </div>
                    <p className="mt-1 text-text-secondary">{p.profile_and_need}</p>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Lightbulb className="h-4 w-4 text-cobalt" aria-hidden="true" />
                <CardTitle className="text-base">AI Recommendations</CardTitle>
              </div>
              <Link to="/optimization" className="text-xs font-semibold text-cobalt hover:underline">
                Optimize →
              </Link>
            </div>
            <CardDescription>
              Advisory actions from the Analytics &amp; Optimization Agent.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {recommendations.length === 0 ? (
              <p className="text-xs text-text-muted">
                Open Analytics or Optimization to inspect low-reach recommendations and
                simulated before/after projections.
              </p>
            ) : (
              <ul className="flex flex-col gap-2.5 text-xs">
                {recommendations.slice(0, 3).map((rec, idx) => (
                  <li
                    key={rec}
                    className="flex items-start gap-2.5 rounded-xl border border-deep-blue bg-canvas/70 p-3 text-text-primary"
                  >
                    <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-[#EDE6FF] font-mono text-[11px] font-semibold text-[#6D28D9]">
                      {idx + 1}
                    </span>
                    <span>{rec}</span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Recent Activities & Top Campaigns */}
      {runs.length > 0 && (
        <div className="grid gap-5 lg:grid-cols-3">
          <Card className="lg:col-span-2" padding="none">
            <div className="flex items-center justify-between border-b border-deep-blue px-5 py-4">
              <div className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-cobalt" aria-hidden="true" />
                <h2 className="font-display text-base font-semibold text-text-primary">
                  Recent Activities
                </h2>
              </div>
              <Link to="/reports" className="text-xs font-semibold text-cobalt hover:underline">
                View all →
              </Link>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">
                <thead className="border-b border-deep-blue bg-canvas/80">
                  <tr>
                    <th className="px-5 py-2.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-text-secondary">
                      Campaign
                    </th>
                    <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-text-secondary">
                      Status
                    </th>
                    <th className="px-4 py-2.5 text-right text-[11px] font-semibold uppercase tracking-[0.06em] text-text-secondary">
                      Date
                    </th>
                    <th className="px-5 py-2.5 text-right text-[11px] font-semibold uppercase tracking-[0.06em] text-text-secondary">
                      Action
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-deep-blue/70">
                  {recentRuns.map((run) => {
                    const isCurrent = activeRun?.run_id === run.run_id;
                    return (
                      <tr
                        key={run.run_id}
                        className={isCurrent ? 'bg-surface-elevated/45' : 'hover:bg-canvas/50'}
                      >
                        <td className="px-5 py-3">
                          <p className="font-semibold text-text-primary">{run.business_name}</p>
                          <p className="line-clamp-1 max-w-xs text-xs text-text-secondary">
                            {formatWorkflowStatus(run.workflow_status)}
                          </p>
                        </td>
                        <td className="px-4 py-3">
                          <Badge variant={approvalBadgeVariant(run.approval_status)}>
                            {formatApprovalStatus(run.approval_status)}
                          </Badge>
                        </td>
                        <td className="px-4 py-3 text-right text-xs text-text-muted whitespace-nowrap">
                          {formatShortDate(run.created_at)}
                        </td>
                        <td className="px-5 py-3 text-right">
                          <Button
                            size="sm"
                            variant={isCurrent ? 'secondary' : 'outline'}
                            onClick={() => void loadRun(run.run_id)}
                          >
                            {isCurrent ? 'Active' : 'Open'}
                          </Button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">Top Campaigns</CardTitle>
              <CardDescription>Highest planned budgets in workspace.</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-2.5">
              {topRuns.map((run) => (
                <div
                  key={run.run_id}
                  className="flex items-center justify-between gap-2 rounded-xl border border-deep-blue bg-canvas/65 px-3.5 py-2.5 text-xs"
                >
                  <div className="min-w-0">
                    <p className="truncate font-semibold text-text-primary">{run.business_name}</p>
                    <p className="truncate text-text-muted">{run.campaign_duration_days} days</p>
                  </div>
                  <span className="shrink-0 font-mono font-semibold text-[#6D28D9]">
                    {formatInrCurrency(run.total_budget)}
                  </span>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
