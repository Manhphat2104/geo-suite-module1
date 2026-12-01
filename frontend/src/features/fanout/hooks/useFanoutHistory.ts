import { useCallback, useState } from "react";
import type {
  FanoutHistoryItem,
  FanoutResponse,
} from "../types/fanout.types";
import {
  clearHistory,
  pushHistoryItem,
  readHistory,
  removeHistoryItem,
  toHistoryItem,
} from "../utils/fanoutHistory";

export function useFanoutHistory() {
  const [items, setItems] = useState<FanoutHistoryItem[]>(() => readHistory());

  const record = useCallback((response: FanoutResponse) => {
    setItems(pushHistoryItem(toHistoryItem(response)));
  }, []);

  const recordFailed = useCallback((id: string, topic: string) => {
    setItems(
      pushHistoryItem({
        id,
        topic,
        status: "failed",
        count: 0,
        generatedAt: new Date().toISOString(),
      })
    );
  }, []);

  const remove = useCallback((id: string) => {
    setItems(removeHistoryItem(id));
  }, []);

  const clear = useCallback(() => {
    setItems(clearHistory());
  }, []);

  return { items, record, recordFailed, remove, clear };
}
