import axios from "axios";
import type {
  AgentStats,
  CallRecord,
  DashboardStats,
  RecentCall,
  WebhookPayload,
  WebhookResponse,
} from "../types";

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
  headers: {
    "Content-Type": "application/json",
    "X-API-Key": import.meta.env.VITE_WEBHOOK_SECRET || "test-secret-123",
  },
  timeout: 15000,
});

export default apiClient;

// ---------------------------------------------------------------------------
// API methods
// ---------------------------------------------------------------------------

export async function checkHealth(): Promise<{ status: string; version: string }> {
  const { data } = await apiClient.get("/health");
  return data;
}

export async function sendCall(payload: WebhookPayload): Promise<WebhookResponse> {
  const { data } = await apiClient.post<WebhookResponse>("/webhook/new-call", payload);
  return data;
}

export async function getResult(callId: string): Promise<CallRecord> {
  const { data } = await apiClient.get<CallRecord>(`/result/${encodeURIComponent(callId)}`);
  return data;
}

export async function getDashboardStats(): Promise<DashboardStats> {
  const { data } = await apiClient.get<DashboardStats>("/dashboard/stats");
  return data;
}

export async function getRecentCalls(limit = 10): Promise<RecentCall[]> {
  const { data } = await apiClient.get<RecentCall[]>("/calls", { params: { limit } });
  return data;
}

export async function getAgents(): Promise<AgentStats[]> {
  const { data } = await apiClient.get<AgentStats[]>("/agents");
  return data;
}

export async function getAgentStats(agentId: string, days = 30): Promise<AgentStats> {
  const { data } = await apiClient.get<AgentStats>(
    `/agent/${encodeURIComponent(agentId)}/stats`,
    { params: { days } },
  );
  return data;
}
