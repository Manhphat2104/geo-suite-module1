export type FanoutStatus = "success" | "partial" | "failed";

export type FanoutIntent =
  | "definition"
  | "how_to"
  | "comparison"
  | "price_cost"
  | "alternatives"
  | "pros_cons_review"
  | "local_context"
  | "trend_latest"
  | "other";

export interface FanoutGenerateRequest {
  prompt: string;
  topic: string;
  optimize_prompt?: string | null;
}

export interface FanoutQueryItem {
  query: string;
  intent: FanoutIntent;
}

export interface FanoutResponse {
  id: string;
  topic: string;
  fanout_queries: FanoutQueryItem[];
  generated_at: string;
  model_used?: string | null;
  prompt_version: string;
  status: FanoutStatus;
}

export type FanoutFieldName = "prompt" | "topic" | "optimize_prompt";

export type FanoutFieldErrors = Partial<Record<FanoutFieldName, string>>;

export interface FanoutValidationIssue {
  field?: string;
  message?: string;
  type?: string;
}

export interface FanoutErrorDetails {
  errors?: FanoutValidationIssue[];
  fanout_id?: string;
  reason?: string;
  raw_text?: string;
  provider_error?: string;
  model?: string;
  error?: string;
}

export interface FanoutParsedError {
  code: string;
  message: string;
  status?: number;
  details: FanoutErrorDetails;
  fieldErrors: FanoutFieldErrors;
  fanoutId?: string;
  reason?: string;
  isNetworkError: boolean;
}

export interface FanoutHistoryItem {
  id: string;
  topic: string;
  status: FanoutStatus;
  count: number;
  generatedAt: string;
}
