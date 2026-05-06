import axios from "axios";
import type {
  AgentStats,
  CallRecord,
  DashboardStats,
  RecentCall,
  WebhookPayload,
  WebhookResponse,
} from "../types";

const API_BASE_URL =
  (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8000";
const API_KEY =
  (import.meta.env.VITE_WEBHOOK_SECRET as string | undefined) ?? "test-secret-123";

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
    "X-API-Key": API_KEY,
  },
  timeout: 15000,
});

// ---------------------------------------------------------------------------
// API methods
// ---------------------------------------------------------------------------

export async function checkHealth(): Promise<{ status: string; version: string }> {
  const { data } = await api.get("/health");
  return data;
}

export async function sendCall(payload: WebhookPayload): Promise<WebhookResponse> {
  const { data } = await api.post<WebhookResponse>("/webhook/new-call", payload);
  return data;
}

export async function getResult(callId: string): Promise<CallRecord> {
  const { data } = await api.get<CallRecord>(`/result/${encodeURIComponent(callId)}`);
  return data;
}

export async function getDashboardStats(): Promise<DashboardStats> {
  const { data } = await api.get<DashboardStats>("/dashboard/stats");
  return data;
}

export async function getRecentCalls(limit = 10): Promise<RecentCall[]> {
  const { data } = await api.get<RecentCall[]>("/calls", { params: { limit } });
  return data;
}

export async function getAgents(): Promise<AgentStats[]> {
  const { data } = await api.get<AgentStats[]>("/agents");
  return data;
}

export async function getAgentStats(agentId: string, days = 30): Promise<AgentStats> {
  const { data } = await api.get<AgentStats>(
    `/agent/${encodeURIComponent(agentId)}/stats`,
    { params: { days } },
  );
  return data;
}
