export type ModuleId = "fanout";

export interface ApiErrorDetail {
  code?: string;
  message?: string;
  details?: unknown;
}

export interface ApiErrorEnvelope {
  error?: ApiErrorDetail;
}

export interface HealthResponse {
  status: string;
}

export interface ModulePingResponse {
  module: string;
  status: string;
}
