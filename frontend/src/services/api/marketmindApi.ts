import type {
  ApiFinalMarketingReport,
  ApprovalActionRequest,
  BusinessAnalysisResponse,
  BusinessGoalInputPayload,
  BusinessProfileDefaultResponse,
  CampaignBriefRecordResponse,
  HealthResponse,
  LowReachAnalyticsResponse,
  LowReachMetricsInput,
  WorkflowAnalyticsResponse,
  WorkflowRunDetailResponse,
  WorkflowRunListResponse,
} from '@/types/api';
import { apiRequest } from './httpClient';

export const marketmindApi = {
  getHealth(signal?: AbortSignal): Promise<HealthResponse> {
    return apiRequest<HealthResponse>('/health', { signal });
  },

  getDefaultBusinessProfile(signal?: AbortSignal): Promise<BusinessProfileDefaultResponse> {
    return apiRequest<BusinessProfileDefaultResponse>('/business-profile/default', { signal });
  },

  runWorkflow(payload: BusinessGoalInputPayload): Promise<WorkflowRunDetailResponse> {
    return apiRequest<WorkflowRunDetailResponse>('/workflows/run', {
      method: 'POST',
      body: payload,
      timeoutMs: 45000,
    });
  },

  listWorkflowRuns(limit = 20, signal?: AbortSignal): Promise<WorkflowRunListResponse> {
    return apiRequest<WorkflowRunListResponse>(`/workflows?limit=${limit}`, { signal });
  },

  getWorkflowRun(runId: string, signal?: AbortSignal): Promise<WorkflowRunDetailResponse> {
    return apiRequest<WorkflowRunDetailResponse>(`/workflows/${encodeURIComponent(runId)}`, {
      signal,
    });
  },

  submitApproval(runId: string, body: ApprovalActionRequest): Promise<WorkflowRunDetailResponse> {
    return apiRequest<WorkflowRunDetailResponse>(
      `/workflows/${encodeURIComponent(runId)}/approval`,
      {
        method: 'POST',
        body,
        timeoutMs: 30000,
      },
    );
  },

  getWorkflowAnalytics(
    runId: string,
    dataStatus: 'SIMULATED' | 'REAL' = 'SIMULATED',
    signal?: AbortSignal,
  ): Promise<WorkflowAnalyticsResponse> {
    return apiRequest<WorkflowAnalyticsResponse>(
      `/workflows/${encodeURIComponent(runId)}/analytics?data_status=${dataStatus}`,
      { signal },
    );
  },

  getWorkflowReport(runId: string, signal?: AbortSignal): Promise<ApiFinalMarketingReport> {
    return apiRequest<ApiFinalMarketingReport>(`/workflows/${encodeURIComponent(runId)}/report`, {
      signal,
    });
  },

  getLowReachSample(signal?: AbortSignal): Promise<LowReachAnalyticsResponse> {
    return apiRequest<LowReachAnalyticsResponse>('/workflows/analytics/low-reach-sample', {
      signal,
    });
  },

  getLatestAnalytics(signal?: AbortSignal): Promise<LowReachAnalyticsResponse> {
    return apiRequest<LowReachAnalyticsResponse>('/workflows/analytics/latest', {
      signal,
    });
  },

  analyzeLowReachMetrics(
    payload: LowReachMetricsInput,
    briefId?: string | null,
    signal?: AbortSignal,
  ): Promise<LowReachAnalyticsResponse> {
    const query = briefId ? `?brief_id=${encodeURIComponent(briefId)}` : '';
    return apiRequest<LowReachAnalyticsResponse>(`/workflows/analytics/low-reach-optimize${query}`, {
      method: 'POST',
      body: payload,
      timeoutMs: 30000,
      signal,
    });
  },

  analyzeCampaignBrief(
    payload: BusinessGoalInputPayload,
    briefId?: string | null,
    signal?: AbortSignal,
  ): Promise<BusinessAnalysisResponse> {
    const query = briefId ? `?brief_id=${encodeURIComponent(briefId)}` : '';
    return apiRequest<BusinessAnalysisResponse>(`/business-profile/analyze${query}`, {
      method: 'POST',
      body: payload,
      timeoutMs: 30000,
      signal,
    });
  },

  getLatestAnalysis(signal?: AbortSignal): Promise<BusinessAnalysisResponse | null> {
    return apiRequest<BusinessAnalysisResponse | null>('/business-profile/analysis/latest', {
      signal,
    });
  },

  saveCampaignBrief(
    payload: BusinessGoalInputPayload,
    signal?: AbortSignal,
  ): Promise<CampaignBriefRecordResponse> {
    return apiRequest<CampaignBriefRecordResponse>('/business-profile/brief', {
      method: 'POST',
      body: payload,
      signal,
    });
  },

  getLatestCampaignBrief(
    signal?: AbortSignal,
  ): Promise<CampaignBriefRecordResponse | null> {
    return apiRequest<CampaignBriefRecordResponse | null>('/business-profile/brief/latest', {
      signal,
    });
  },

  updateCampaignBrief(
    briefId: string,
    payload: BusinessGoalInputPayload,
    signal?: AbortSignal,
  ): Promise<CampaignBriefRecordResponse> {
    return apiRequest<CampaignBriefRecordResponse>(
      `/business-profile/brief/${encodeURIComponent(briefId)}`,
      {
        method: 'PUT',
        body: payload,
        signal,
      },
    );
  },
};
