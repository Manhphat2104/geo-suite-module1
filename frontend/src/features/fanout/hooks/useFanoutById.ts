import { useQuery } from "@tanstack/react-query";
import { fanoutApi } from "../api/fanoutApi";
import type { FanoutResponse } from "../types/fanout.types";

export const fanoutKeys = {
  ping: ["fanout-ping"] as const,
  detail: (id: string) => ["fanout", id] as const,
};

export function useFanoutById(id: string | null) {
  return useQuery<FanoutResponse>({
    queryKey: ["fanout", id],
    queryFn: () => fanoutApi.getById(id ?? ""),
    enabled: Boolean(id),
    retry: false,
    staleTime: Number.POSITIVE_INFINITY,
  });
}
