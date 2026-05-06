export type IssueLevel = "critical" | "warning" | "tip";

export interface Issue {
  level: IssueLevel;
  category: string;
  description: string;
  recommendation: string;
}

export interface StageScores {
  greeting: number;
  needs_discovery: number;
  presentation: number;
  objection_handling: number;
  closing: number;
}

export interface Analysis {
  score: number;
  stage_scores?: StageScores | null;
  confidence_level: string;
  sale_probability: string;
  summary: string;
  issues: Issue[];
  positive_aspects: string[];
  critical_count: number;
  warning_count: number;
  tip_count: number;
  language_detected: string;
}

export interface CallRecord {
  id?: number;
  call_id: string;
  agent_id: string;
  audio_path?: string;
  duration?: number | null;
  transcript?: string | null;
  score?: number | null;
  analysis_json?: Analysis | null;
  status: "pending" | "done" | "error";
  error_message?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface RecentCall {
  call_id: string;
  agent_id: string;
  score: number | null;
  status: "pending" | "done" | "error";
  error_message?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface DashboardStats {
  today_calls: number;
  average_score: number | null;
  critical_count: number;
  top_agent: {
    agent_id: string;
    average_score: number;
    calls: number;
  } | null;
}

export interface AgentStats {
  agent_id: string;
  total_calls: number;
  average_score: number | null;
  critical_errors_avg: number | null;
  last_call_at?: string;
  days?: number;
}

export interface WebhookPayload {
  call_id: string;
  agent_id: string;
  audio_path?: string | null;
  transcript?: string | null;
  duration?: number | null;
  customer_phone?: string | null;
  agent_name?: string | null;
  metadata?: Record<string, unknown> | null;
}

export interface WebhookResponse {
  status: string;
  call_id: string;
}
