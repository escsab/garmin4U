import {
  AgentReportResponse,
  ChatMessageResponse,
  CorrelationsResponse,
  HealthDashboardResponse,
  HomeOverviewResponse,
  MicrocycleResponse,
  PerformanceDashboardResponse,
  RecommendationResponse,
  RunningDashboardResponse,
  SyncResponse,
  StrengthDashboardResponse,
  TodayDashboardResponse,
  TimelineResponse,
} from '@/lib/types';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    cache: 'no-store',
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers || {}),
    },
  });

  if (!response.ok) {
    let detail = `API error ${response.status}`;
    try {
      const body = await response.json();
      if (body?.message) detail = String(body.message);
      else if (body?.detail) detail = String(body.detail);
    } catch {
      try {
        const text = await response.text();
        if (text) detail = text;
      } catch {
        // ignore nested parse failures and keep fallback detail
      }
    }
    throw new Error(detail);
  }

  return response.json() as Promise<T>;
}

export async function triggerSync(startDate?: string, endDate?: string): Promise<SyncResponse> {
  return apiFetch('/api/sync/garmin', {
    method: 'POST',
    body: JSON.stringify({
      start_date: startDate ?? null,
      end_date: endDate ?? null,
    }),
  });
}

export function getHomeOverview(): Promise<HomeOverviewResponse> {
  return apiFetch('/api/dashboard/home');
}

export function getTodayDashboard(): Promise<TodayDashboardResponse> {
  return apiFetch('/api/dashboard/today');
}

export function getHealthDashboard(startDate?: string, endDate?: string): Promise<HealthDashboardResponse> {
  const params = new URLSearchParams();
  if (startDate) params.set('start_date', startDate);
  if (endDate) params.set('end_date', endDate);
  return apiFetch(`/api/dashboard/health${params.toString() ? `?${params}` : ''}`);
}

export function getPerformanceDashboard(
  startDate?: string,
  endDate?: string,
): Promise<PerformanceDashboardResponse> {
  const params = new URLSearchParams();
  if (startDate) params.set('start_date', startDate);
  if (endDate) params.set('end_date', endDate);
  return apiFetch(`/api/dashboard/performance${params.toString() ? `?${params}` : ''}`);
}

export function getRunningDashboard(startDate?: string, endDate?: string): Promise<RunningDashboardResponse> {
  const params = new URLSearchParams();
  if (startDate) params.set('start_date', startDate);
  if (endDate) params.set('end_date', endDate);
  return apiFetch(`/api/dashboard/running${params.toString() ? `?${params}` : ''}`);
}

export function getStrengthDashboard(startDate?: string, endDate?: string): Promise<StrengthDashboardResponse> {
  const params = new URLSearchParams();
  if (startDate) params.set('start_date', startDate);
  if (endDate) params.set('end_date', endDate);
  return apiFetch(`/api/dashboard/strength${params.toString() ? `?${params}` : ''}`);
}

export function getCorrelations(startDate?: string, endDate?: string): Promise<CorrelationsResponse> {
  const params = new URLSearchParams();
  if (startDate) params.set('start_date', startDate);
  if (endDate) params.set('end_date', endDate);
  return apiFetch(`/api/dashboard/correlations${params.toString() ? `?${params}` : ''}`);
}

export function getTimeline(startDate?: string, endDate?: string): Promise<TimelineResponse> {
  const params = new URLSearchParams();
  if (startDate) params.set('start_date', startDate);
  if (endDate) params.set('end_date', endDate);
  return apiFetch(`/api/dashboard/timeline${params.toString() ? `?${params}` : ''}`);
}

export function getRecommendations(): Promise<RecommendationResponse> {
  return apiFetch('/api/coach/recommendations');
}

export function getMicrocycle(): Promise<MicrocycleResponse> {
  return apiFetch('/api/coach/microcycle');
}

export function getWeekAnalysis(): Promise<AgentReportResponse> {
  return apiFetch('/api/coach/analysis/week');
}

export function getMonthAnalysis(): Promise<AgentReportResponse> {
  return apiFetch('/api/coach/analysis/month');
}

export function getRecoveryAnalysis(): Promise<AgentReportResponse> {
  return apiFetch('/api/coach/analysis/recovery');
}

export function getStrengthAnalysis(): Promise<AgentReportResponse> {
  return apiFetch('/api/coach/analysis/strength');
}

export function sendCoachMessage(payload: {
  message: string;
  session_id?: string | null;
}): Promise<ChatMessageResponse> {
  return apiFetch('/api/coach/chat', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}
