import { httpClient } from "../../../shared/api/httpClient";
import type { ModulePingResponse } from "../../../shared/types/api";
import type {
  FanoutGenerateRequest,
  FanoutResponse,
} from "../types/fanout.types";

const BASE_PATH = "/api/v1/fanout";

const GENERATE_TIMEOUT_MS = 120_000;

export const fanoutApi = {
  ping: async (): Promise<ModulePingResponse> => {
    const { data } = await httpClient.get<ModulePingResponse>(
      `${BASE_PATH}/ping`
    );
    return data;
  },

  generate: async (payload: FanoutGenerateRequest): Promise<FanoutResponse> => {
    const { data } = await httpClient.post<FanoutResponse>(
      `${BASE_PATH}/generate`,
      payload,
      { timeout: GENERATE_TIMEOUT_MS }
    );
    return data;
  },

  getById: async (id: string): Promise<FanoutResponse> => {
    const { data } = await httpClient.get<FanoutResponse>(
      `${BASE_PATH}/${encodeURIComponent(id)}`
    );
    return data;
  },
};
