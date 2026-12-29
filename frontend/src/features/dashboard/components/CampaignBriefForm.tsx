import { ArrowRight, CheckCircle2, ChevronDown, Play, RotateCcw, Save } from 'lucide-react';
import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { useToast } from '@/app/useToast';
import { useWorkflow } from '@/app/useWorkflow';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Select,
} from '@/components/ui';
import { formatBrandGuardStatus, formatWorkflowStatus } from '@/lib';
import { marketmindApi } from '@/services/api';
import { BusinessAnalysisPanel } from '@/features/workspace/BusinessAnalysisPanel';
import type {
  ApprovalDecision,
  BusinessAnalysisResponse,
  BusinessGoalInputPayload,
} from '@/types';

const DEFAULT_PROHIBITED_CLAIMS = [
  'Guaranteed jobs, placements, income, or outcomes',
  'Unverified certifications or accreditations',
  'Invented testimonials, ratings, partnerships, or discounts',
  'Invented statistics, unsupported superlatives, or false urgency',
];

const BLANK_INPUT: BusinessGoalInputPayload = {
  business_name: '',
  industry: '',
  product_or_offer: '',
  location: '',
  target_audience: '',
  campaign_goal: '',
  campaign_duration_days: 30,
  total_budget: 0,
  target_registrations: 100,
  primary_conversion: 'Completed sign-up or lead form',
  secondary_conversion: 'General enquiry',
  brand_tone: 'Professional, clear, helpful, honest',
  approved_claims: [],
  prohibited_claims: DEFAULT_PROHIBITED_CLAIMS,
  human_approval_decision: 'PENDING',
};

const BRIEF_STORAGE_KEY = 'marketmind:campaign_brief_draft_v1';
const ANALYSIS_STORAGE_KEY = 'marketmind:campaign_brief_analysis_v1';

interface CachedBriefDraft {
  briefId: string | null;
  formState: BusinessGoalInputPayload;
  approvedText: string;
  prohibitedText: string;
}

function readCachedAnalysis(): BusinessAnalysisResponse | null {
  try {
    const raw = window.localStorage.getItem(ANALYSIS_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as BusinessAnalysisResponse) : null;
  } catch {
    return null;
  }
}

function writeCachedAnalysis(data: BusinessAnalysisResponse | null): void {
  try {
    if (data) {
      window.localStorage.setItem(ANALYSIS_STORAGE_KEY, JSON.stringify(data));
    } else {
      window.localStorage.removeItem(ANALYSIS_STORAGE_KEY);
    }
  } catch {
    // Ignore storage errors cleanly
  }
}

function hasMeaningfulBrief(state: BusinessGoalInputPayload): boolean {
  return Boolean(
    state.business_name.trim() ||
      state.industry.trim() ||
      state.location.trim() ||
      state.product_or_offer.trim() ||
      state.target_audience.trim() ||
      state.campaign_goal.trim() ||
      state.total_budget > 0,
  );
}

function readCachedDraft(): CachedBriefDraft | null {
  try {
    const raw = window.localStorage.getItem(BRIEF_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<CachedBriefDraft>;
    if (!parsed.formState) return null;
    return {
      briefId: typeof parsed.briefId === 'string' ? parsed.briefId : null,
      formState: { ...BLANK_INPUT, ...parsed.formState },
      approvedText: typeof parsed.approvedText === 'string' ? parsed.approvedText : '',
      prohibitedText:
        typeof parsed.prohibitedText === 'string'
          ? parsed.prohibitedText
          : DEFAULT_PROHIBITED_CLAIMS.join('\n'),
    };
  } catch {
    return null;
  }
}

function writeCachedDraft(draft: CachedBriefDraft): void {
  try {
    window.localStorage.setItem(BRIEF_STORAGE_KEY, JSON.stringify(draft));
  } catch {
    // Ignore storage quota / privacy mode errors cleanly
  }
}

function clearCachedDraft(): void {
  try {
    window.localStorage.removeItem(BRIEF_STORAGE_KEY);
  } catch {
    // Ignore storage errors
  }
}

function parseListInput(raw: string): string[] {
  return raw
    .split(/\r?\n|,/)
    .map((item) => item.trim())
    .filter(Boolean);
}

export function CampaignBriefForm() {
  const { notify } = useToast();
  const { isRunningWorkflow, startWorkflow } = useWorkflow();
  const initialCache = readCachedDraft();
  const [briefId, setBriefId] = useState<string | null>(initialCache?.briefId ?? null);
  const [formState, setFormState] = useState<BusinessGoalInputPayload>(
    initialCache?.formState ?? BLANK_INPUT,
  );
  const [approvedText, setApprovedText] = useState(initialCache?.approvedText ?? '');
  const [prohibitedText, setProhibitedText] = useState(
    initialCache?.prohibitedText ?? DEFAULT_PROHIBITED_CLAIMS.join('\n'),
  );
  const [advancedOpen, setAdvancedOpen] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [saveStatus, setSaveStatus] = useState<'idle' | 'saving' | 'saved' | 'error'>(
    initialCache && hasMeaningfulBrief(initialCache.formState) ? 'saved' : 'idle',
  );
  const [saveError, setSaveError] = useState<string | null>(null);
  const [lastSavedLabel, setLastSavedLabel] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<BusinessAnalysisResponse | null>(() =>
    readCachedAnalysis(),
  );
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [lastCreated, setLastCreated] = useState<{
    businessName: string;
    status: string;
    guard: string;
  } | null>(null);
  const hydratedRef = useRef(false);
  const dirtyRef = useRef(false);

  const persistBrief = useCallback(
    async (
      targetBriefId: string | null,
      stateToSave: BusinessGoalInputPayload,
      approvedRaw: string,
      prohibitedRaw: string,
    ): Promise<string | null> => {
      if (!hasMeaningfulBrief(stateToSave)) {
        return targetBriefId;
      }
      const payload: BusinessGoalInputPayload = {
        ...stateToSave,
        approved_claims: parseListInput(approvedRaw),
        prohibited_claims: parseListInput(prohibitedRaw),
      };
      setSaveStatus('saving');
      setSaveError(null);
      try {
        const saved = targetBriefId
          ? await marketmindApi.updateCampaignBrief(targetBriefId, payload)
          : await marketmindApi.saveCampaignBrief(payload);
        setBriefId(saved.brief_id);
        writeCachedDraft({
          briefId: saved.brief_id,
          formState: payload,
          approvedText: approvedRaw,
          prohibitedText: prohibitedRaw,
        });
        setSaveStatus('saved');
        setLastSavedLabel(
          new Date(saved.updated_at).toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit',
          }),
        );
        dirtyRef.current = false;
        return saved.brief_id;
      } catch (err) {
        setSaveStatus('error');
        setSaveError(err instanceof Error ? err.message : 'Unable to save Campaign Brief draft.');
        return targetBriefId;
      }
    },
    [setBriefId, setLastSavedLabel, setSaveError, setSaveStatus],
  );

  // Hydrate latest saved Campaign Brief from SQLite on mount
  useEffect(() => {
    const controller = new AbortController();
    async function loadLatestBrief() {
      try {
        const latest = await marketmindApi.getLatestCampaignBrief(controller.signal);
        if (controller.signal.aborted) return;
        if (latest && !dirtyRef.current) {
          const loadedState: BusinessGoalInputPayload = {
            business_name: latest.business_name,
            industry: latest.industry,
            product_or_offer: latest.product_or_offer,
            location: latest.location,
            target_audience: latest.target_audience,
            campaign_goal: latest.campaign_goal,
            campaign_duration_days: latest.campaign_duration_days,
            total_budget: latest.total_budget,
            target_registrations: latest.target_registrations,
            primary_conversion: latest.primary_conversion,
            secondary_conversion: latest.secondary_conversion,
            brand_tone: latest.brand_tone,
            approved_claims: latest.approved_claims,
            prohibited_claims: latest.prohibited_claims,
            human_approval_decision: latest.human_approval_decision,
          };
          const approvedJoined = latest.approved_claims.join('\n');
          const prohibitedJoined = latest.prohibited_claims.join('\n');
          setBriefId(latest.brief_id);
          setFormState(loadedState);
          setApprovedText(approvedJoined);
          setProhibitedText(prohibitedJoined);
          writeCachedDraft({
            briefId: latest.brief_id,
            formState: loadedState,
            approvedText: approvedJoined,
            prohibitedText: prohibitedJoined,
          });
          if (latest.analysis) {
            setAnalysis(latest.analysis);
            writeCachedAnalysis(latest.analysis);
          }
          setSaveStatus('saved');
          setLastSavedLabel(
            new Date(latest.updated_at).toLocaleTimeString([], {
              hour: '2-digit',
              minute: '2-digit',
            }),
          );
        }
      } catch {
        // Keep localStorage cached draft if backend is temporarily unreachable
      } finally {
        hydratedRef.current = true;
      }
    }
    void loadLatestBrief();
    return () => controller.abort();
  }, []);

  // Debounced autosave to SQLite whenever the user edits fields
  useEffect(() => {
    if (!hydratedRef.current || !dirtyRef.current || !hasMeaningfulBrief(formState)) {
      return;
    }
    const timer = window.setTimeout(() => {
      void persistBrief(briefId, formState, approvedText, prohibitedText);
    }, 800);
    return () => window.clearTimeout(timer);
  }, [briefId, formState, approvedText, prohibitedText, persistBrief]);

  const updateField = <K extends keyof BusinessGoalInputPayload>(
    key: K,
    value: BusinessGoalInputPayload[K],
  ) => {
    setValidationError(null);
    dirtyRef.current = true;
    setFormState((prev) => {
      const next = { ...prev, [key]: value };
      writeCachedDraft({
        briefId,
        formState: next,
        approvedText,
        prohibitedText,
      });
      return next;
    });
  };

  const handleSaveDraftClick = async () => {
    if (!hasMeaningfulBrief(formState)) {
      setValidationError('Enter at least one Campaign Brief field before saving a draft.');
      return;
    }
    const savedId = await persistBrief(briefId, formState, approvedText, prohibitedText);
    if (savedId) {
      notify({
        title: 'Campaign Brief draft saved',
        description: 'Your inputs are persisted in SQLite and will stay across refreshes.',
        variant: 'success',
      });
    }
  };

  const handleReset = () => {
    dirtyRef.current = false;
    clearCachedDraft();
    writeCachedAnalysis(null);
    setBriefId(null);
    setFormState(BLANK_INPUT);
    setApprovedText('');
    setProhibitedText(DEFAULT_PROHIBITED_CLAIMS.join('\n'));
    setValidationError(null);
    setSaveStatus('idle');
    setSaveError(null);
    setLastSavedLabel(null);
    setLastCreated(null);
    setAnalysis(null);
    setAnalysisError(null);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const cleaned: BusinessGoalInputPayload = {
      ...formState,
      business_name: formState.business_name.trim(),
      industry: formState.industry.trim() || 'General Business',
      location: formState.location.trim(),
      product_or_offer: formState.product_or_offer.trim(),
      target_audience: formState.target_audience.trim(),
      campaign_goal: formState.campaign_goal.trim(),
      brand_tone: formState.brand_tone.trim() || 'Professional, clear, helpful, honest',
      primary_conversion: formState.primary_conversion.trim() || 'Completed sign-up or lead form',
      secondary_conversion: formState.secondary_conversion.trim() || 'General enquiry',
      approved_claims: parseListInput(approvedText),
      prohibited_claims: parseListInput(prohibitedText),
    };

    if (
      !cleaned.business_name ||
      !cleaned.location ||
      !cleaned.product_or_offer ||
      !cleaned.target_audience ||
      !cleaned.campaign_goal
    ) {
      setValidationError(
        'Please complete Business name, Location, Product or offer, Target audience, and Campaign goal.',
      );
      return;
    }

    if (cleaned.total_budget <= 0) {
      setValidationError('Please enter a proposed campaign budget greater than ₹0.');
      return;
    }

    // Persist exact Campaign Brief values to SQLite before analysis & planning
    const savedBriefId = await persistBrief(briefId, cleaned, approvedText, prohibitedText);

    // Run Automatic Business Analysis and persist it linked to savedBriefId
    setIsAnalyzing(true);
    setAnalysisError(null);
    try {
      const analysisResult = await marketmindApi.analyzeCampaignBrief(cleaned, savedBriefId);
      setAnalysis(analysisResult);
      writeCachedAnalysis(analysisResult);
    } catch (err) {
      setAnalysisError(
        err instanceof Error
          ? err.message
          : 'Unable to complete automatic business analysis right now.',
      );
    } finally {
      setIsAnalyzing(false);
    }

    const created = await startWorkflow(cleaned);
    if (created) {
      const statusLabel = formatWorkflowStatus(created.workflow_status);
      const guardLabel = formatBrandGuardStatus(
        created.brand_guard_output?.overall_status ?? 'PENDING',
      );
      setLastCreated({
        businessName: created.business_name,
        status: statusLabel,
        guard: guardLabel,
      });
      notify({
        title: `Workflow ready for ${created.business_name}`,
        description: `Status: ${statusLabel} · Brand Guard: ${guardLabel}`,
        variant:
          created.workflow_status === 'COMPLETED'
            ? 'success'
            : created.workflow_status === 'FAILED'
              ? 'error'
              : 'warning',
      });
    }
  };

  return (
    <div className="flex flex-col gap-6">
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <CardTitle>Campaign Brief</CardTitle>
            <CardDescription>
              Describe your business, audience, objective, and budget assumptions to generate a
              structured marketing plan and simulation.
            </CardDescription>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {saveStatus === 'saving' && <Badge variant="violet">Saving…</Badge>}
            {saveStatus === 'saved' && (
              <Badge variant="emerald">
                {lastSavedLabel ? `Saved · ${lastSavedLabel}` : 'Saved'}
              </Badge>
            )}
            {saveStatus === 'error' && (
              <Badge variant="warning">Save Error</Badge>
            )}
            <Button
              type="button"
              variant="secondary"
              size="sm"
              leftIcon={<Save className="h-3.5 w-3.5" />}
              disabled={saveStatus === 'saving'}
              onClick={() => void handleSaveDraftClick()}
            >
              Save Draft
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              leftIcon={<RotateCcw className="h-3.5 w-3.5" />}
              onClick={handleReset}
            >
              Clear Form
            </Button>
          </div>
        </div>
        {saveError && (
          <p className="mt-2 text-xs text-amber-500">Draft save issue: {saveError}</p>
        )}
      </CardHeader>

      <CardContent>
        <form onSubmit={(e) => void handleSubmit(e)} className="flex w-full min-w-0 flex-col gap-5">
          {validationError && (
            <p
              role="alert"
              className="rounded-[4px] border border-rose/40 bg-[var(--mm-rose-soft)] px-3.5 py-2.5 text-xs text-[var(--mm-rose-text)]"
            >
              {validationError}
            </p>
          )}

          {lastCreated && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-[5px] border border-emerald/40 bg-[var(--mm-sage-soft)] px-4 py-3 text-xs text-[var(--mm-sage-text)]">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald" aria-hidden="true" />
                <span>
                  Campaign generated for <strong>{lastCreated.businessName}</strong> ·{' '}
                  {lastCreated.status} · Brand Guard: {lastCreated.guard}
                </span>
              </div>
              <Link
                to="/workflow"
                className="inline-flex items-center gap-1 font-semibold text-text-primary hover:underline"
              >
                Open Strategy Workflow
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </div>
          )}

          <div className="grid min-w-0 gap-4 md:grid-cols-2">
            <Input
              label="Business name"
              placeholder="e.g., Horizon Coffee Roasters"
              required
              value={formState.business_name}
              onChange={(e) => updateField('business_name', e.target.value)}
            />
            <Input
              label="Industry"
              placeholder="e.g., Retail, SaaS, Education, Healthcare"
              value={formState.industry}
              onChange={(e) => updateField('industry', e.target.value)}
            />
            <Input
              label="Location / Market"
              placeholder="e.g., Bengaluru, Karnataka"
              required
              value={formState.location}
              onChange={(e) => updateField('location', e.target.value)}
            />
            <Input
              label="Product or offer"
              placeholder="e.g., Core product, service, or campaign offer"
              required
              value={formState.product_or_offer}
              onChange={(e) => updateField('product_or_offer', e.target.value)}
            />
            <div className="md:col-span-2">
              <Input
                label="Target audience"
                placeholder="e.g., Remote founders and design teams aged 25–42"
                required
                value={formState.target_audience}
                onChange={(e) => updateField('target_audience', e.target.value)}
              />
            </div>
          </div>

          <div className="grid min-w-0 gap-4 md:grid-cols-2">
            <Input
              label="Campaign goal"
              placeholder="e.g., Generate 100 qualified leads within 30 days"
              required
              value={formState.campaign_goal}
              onChange={(e) => updateField('campaign_goal', e.target.value)}
            />
            <Select
              label="Review & approval mode"
              value={formState.human_approval_decision}
              onChange={(e) =>
                updateField('human_approval_decision', e.target.value as ApprovalDecision)
              }
              options={[
                { value: 'PENDING', label: 'Pause for review before simulation (Recommended)' },
                { value: 'APPROVED', label: 'Run full strategy & forecast simulation immediately' },
                {
                  value: 'REVISION_REQUESTED',
                  label: 'Hold draft for team revision',
                },
                { value: 'REJECTED', label: 'Block simulation execution' },
              ]}
            />
          </div>

          <div className="grid min-w-0 gap-4 sm:grid-cols-3">
            <Input
              label="Proposed budget (₹)"
              type="number"
              min={1}
              step={1}
              placeholder="e.g., 10000"
              monospace
              required
              value={formState.total_budget || ''}
              onChange={(e) =>
                updateField('total_budget', Math.max(0, Number(e.target.value) || 0))
              }
            />
            <Input
              label="Campaign duration (days)"
              type="number"
              min={1}
              max={365}
              monospace
              required
              value={formState.campaign_duration_days}
              onChange={(e) =>
                updateField('campaign_duration_days', Math.max(1, Number(e.target.value) || 1))
              }
            />
            <Input
              label="Target conversions"
              type="number"
              min={1}
              monospace
              required
              value={formState.target_registrations}
              onChange={(e) =>
                updateField('target_registrations', Math.max(1, Number(e.target.value) || 1))
              }
            />
          </div>

          {/* Expandable Brand Guidelines & Conversion Definitions */}
          <div className="rounded-[5px] border border-deep-blue bg-canvas/50">
            <button
              type="button"
              onClick={() => setAdvancedOpen((prev) => !prev)}
              aria-expanded={advancedOpen}
              className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs font-medium text-text-secondary transition-colors hover:text-text-primary cursor-pointer"
            >
              <span>Brand guidelines &amp; conversion definitions (optional)</span>
              <ChevronDown
                className={`h-4 w-4 transition-transform duration-150 ${advancedOpen ? 'rotate-180' : ''}`}
                aria-hidden="true"
              />
            </button>
            {advancedOpen && (
              <div className="grid gap-4 border-t border-deep-blue p-4 md:grid-cols-2">
                <Input
                  label="Brand tone"
                  placeholder="e.g., Clear, confident, warm"
                  value={formState.brand_tone}
                  onChange={(e) => updateField('brand_tone', e.target.value)}
                />
                <Input
                  label="Primary conversion action"
                  placeholder="e.g., Completed sign-up or demo booking"
                  value={formState.primary_conversion}
                  onChange={(e) => updateField('primary_conversion', e.target.value)}
                />
                <div className="flex flex-col gap-1.5">
                  <label
                    htmlFor="brief-approved-claims"
                    className="text-xs font-medium text-text-secondary"
                  >
                    Approved claims (one per line or comma-separated)
                  </label>
                  <textarea
                    id="brief-approved-claims"
                    rows={3}
                    value={approvedText}
                    onChange={(e) => {
                      const nextApproved = e.target.value;
                      dirtyRef.current = true;
                      setApprovedText(nextApproved);
                      writeCachedDraft({
                        briefId,
                        formState,
                        approvedText: nextApproved,
                        prohibitedText,
                      });
                    }}
                    placeholder="Add verified facts or claims Brand Guard should allow..."
                    className="w-full rounded-[4px] border border-[var(--mm-border-strong)] bg-surface px-3 py-2 text-xs text-text-primary placeholder:text-text-muted focus:border-cobalt focus:outline-none focus:ring-2 focus:ring-cobalt/20"
                  />
                </div>
                <div className="flex flex-col gap-1.5">
                  <label
                    htmlFor="brief-prohibited-claims"
                    className="text-xs font-medium text-text-secondary"
                  >
                    Prohibited claims (one per line)
                  </label>
                  <textarea
                    id="brief-prohibited-claims"
                    rows={3}
                    value={prohibitedText}
                    onChange={(e) => {
                      const nextProhibited = e.target.value;
                      dirtyRef.current = true;
                      setProhibitedText(nextProhibited);
                      writeCachedDraft({
                        briefId,
                        formState,
                        approvedText,
                        prohibitedText: nextProhibited,
                      });
                    }}
                    className="w-full rounded-[4px] border border-[var(--mm-border-strong)] bg-surface px-3 py-2 text-xs text-text-primary placeholder:text-text-muted focus:border-cobalt focus:outline-none focus:ring-2 focus:ring-cobalt/20"
                  />
                </div>
              </div>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <p className="text-xs text-text-secondary">
              Simulation only. No live ads are published, no real money is spent, and no external
              emails are sent.
            </p>
            <Button
              type="submit"
              variant="primary"
              isLoading={isRunningWorkflow}
              leftIcon={<Play className="h-4 w-4" />}
            >
              Generate Marketing Plan
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
    <BusinessAnalysisPanel
      analysis={analysis}
      isLoading={isAnalyzing}
      error={analysisError}
    />
    </div>
  );
}
