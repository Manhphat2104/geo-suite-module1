import { httpClient } from "./httpClient";
import type { HealthResponse, ModulePingResponse } from "../types/api";

export type ModulePingEndpoint = "/api/v1/fanout/ping";

export const systemApi = {
  checkHealth: async (): Promise<HealthResponse> => {
    const { data } = await httpClient.get<HealthResponse>("/health");
    return data;
  },

  pingModule: async (
    endpoint: ModulePingEndpoint
  ): Promise<ModulePingResponse> => {
    const { data } = await httpClient.get<ModulePingResponse>(endpoint);
    return data;
  },
};
