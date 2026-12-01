import { HISTORY_LIMIT, HISTORY_STORAGE_KEY } from "../constants";
import type { FanoutHistoryItem, FanoutResponse } from "../types/fanout.types";

const UUID_PATTERN =
  /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;

function isHistoryItem(value: unknown): value is FanoutHistoryItem {
  if (typeof value !== "object" || value === null) {
    return false;
  }

  const item = value as Record<string, unknown>;

  return (
    typeof item.id === "string" &&
    typeof item.topic === "string" &&
    typeof item.generatedAt === "string" &&
    typeof item.count === "number" &&
    (item.status === "success" ||
      item.status === "partial" ||
      item.status === "failed")
  );
}

export function readHistory(): FanoutHistoryItem[] {
  try {
    const raw = window.localStorage.getItem(HISTORY_STORAGE_KEY);
    if (!raw) {
      return [];
    }

    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      return [];
    }

    return parsed.filter(isHistoryItem).slice(0, HISTORY_LIMIT);
  } catch {
    return [];
  }
}

function writeHistory(items: FanoutHistoryItem[]): void {
  try {
    window.localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(items));
  } catch {
    return;
  }
}

export function pushHistoryItem(
  item: FanoutHistoryItem
): FanoutHistoryItem[] {
  const next = [
    item,
    ...readHistory().filter((entry) => entry.id !== item.id),
  ].slice(0, HISTORY_LIMIT);

  writeHistory(next);
  return next;
}

export function removeHistoryItem(id: string): FanoutHistoryItem[] {
  const next = readHistory().filter((entry) => entry.id !== id);
  writeHistory(next);
  return next;
}

export function clearHistory(): FanoutHistoryItem[] {
  writeHistory([]);
  return [];
}

export function toHistoryItem(response: FanoutResponse): FanoutHistoryItem {
  return {
    id: response.id,
    topic: response.topic,
    status: response.status,
    count: response.fanout_queries.length,
    generatedAt: response.generated_at,
  };
}

export function extractFanoutId(raw: string): string | null {
  const match = raw.trim().match(UUID_PATTERN);
  return match ? match[0].toLowerCase() : null;
}
