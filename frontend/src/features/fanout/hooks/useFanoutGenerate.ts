import { useMutation } from "@tanstack/react-query";
import { fanoutApi } from "../api/fanoutApi";
import type {
  FanoutGenerateRequest,
  FanoutResponse,
} from "../types/fanout.types";

export function useFanoutGenerate() {
  return useMutation<FanoutResponse, unknown, FanoutGenerateRequest>({
    mutationKey: ["fanout-generate"],
    mutationFn: (payload) => fanoutApi.generate(payload),
    retry: false,
  });
}
