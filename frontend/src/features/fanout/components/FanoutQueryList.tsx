import { useEffect, useMemo, useState } from "react";
import {
  Check,
  ChevronDown,
  ChevronRight,
  Copy,
  Search,
} from "lucide-react";
import { INTENT_ORDER } from "../constants";
import type { FanoutIntent, FanoutQueryItem } from "../types/fanout.types";
import { copyToClipboard } from "../utils/fanoutExport";
import { IntentBadge } from "./IntentBadge";

interface FanoutQueryListProps {
  queries: FanoutQueryItem[];
}

export function FanoutQueryList({ queries }: FanoutQueryListProps) {
  const [search, setSearch] = useState("");
  const [collapsed, setCollapsed] = useState<FanoutIntent[]>([]);
  const [copiedQuery, setCopiedQuery] = useState<string | null>(null);

  useEffect(() => {
    if (!copiedQuery) {
      return;
    }

    const timer = window.setTimeout(() => setCopiedQuery(null), 2000);
    return () => window.clearTimeout(timer);
  }, [copiedQuery]);

  const keyword = search.trim().toLowerCase();

  const groups = useMemo(() => {
    const filtered = queries.filter(
      (item) => keyword.length === 0 || item.query.toLowerCase().includes(keyword)
    );

    return INTENT_ORDER.map((intent) => ({
      intent,
      items: filtered.filter((item) => item.intent === intent),
    })).filter((group) => group.items.length > 0);
  }, [queries, keyword]);

  const numbering = useMemo(() => {
    const map = new Map<string, number>();
    let index = 0;

    for (const group of groups) {
      for (const item of group.items) {
        index += 1;
        map.set(`${item.intent}::${item.query}`, index);
      }
    }

    return map;
  }, [groups]);

  const toggleGroup = (intent: FanoutIntent) => {
    setCollapsed((previous) =>
      previous.includes(intent)
        ? previous.filter((entry) => entry !== intent)
        : [...previous, intent]
    );
  };

  const handleCopy = async (query: string) => {
    const copied = await copyToClipboard(query);
    if (copied) {
      setCopiedQuery(query);
    }
  };

  return (
    <section className="rounded-xl border border-slate-200 bg-white">
      <div className="flex flex-col gap-3 border-b border-slate-200 p-4 sm:flex-row sm:items-center sm:justify-between">
        <h3 className="text-sm font-semibold text-slate-900">
          Danh sách query theo intent
        </h3>
        <div className="relative sm:w-64">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Lọc theo nội dung..."
            aria-label="Lọc query theo nội dung"
            className="w-full rounded-lg border border-slate-300 bg-white py-1.5 pl-9 pr-3 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-indigo-400 focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>
      </div>

      {groups.length === 0 ? (
        <p className="p-6 text-center text-sm text-slate-500">
          Không có query nào khớp từ khóa.
        </p>
      ) : (
        <div className="divide-y divide-slate-100">
          {groups.map((group) => {
            const isCollapsed = collapsed.includes(group.intent);

            return (
              <div key={group.intent} className="p-4">
                <button
                  type="button"
                  onClick={() => toggleGroup(group.intent)}
                  className="flex w-full items-center gap-2 text-left"
                  aria-expanded={!isCollapsed}
                >
                  {isCollapsed ? (
                    <ChevronRight className="h-4 w-4 text-slate-400" />
                  ) : (
                    <ChevronDown className="h-4 w-4 text-slate-400" />
                  )}
                  <IntentBadge intent={group.intent} />
                  <span className="text-xs text-slate-500">
                    {group.items.length} query
                  </span>
                </button>

                {isCollapsed ? null : (
                  <ul className="mt-3 space-y-2">
                    {group.items.map((item) => {
                      const index =
                        numbering.get(`${item.intent}::${item.query}`) ?? 0;
                      const isCopied = copiedQuery === item.query;

                      return (
                        <li
                          key={`${item.intent}-${item.query}`}
                          className="flex items-start gap-3 rounded-lg border border-slate-100 bg-slate-50/60 px-3 py-2"
                        >
                          <span className="mt-0.5 w-6 shrink-0 text-right text-xs font-semibold text-slate-400">
                            {index}
                          </span>
                          <p className="flex-1 text-sm leading-relaxed text-slate-800">
                            {item.query}
                          </p>
                          <button
                            type="button"
                            onClick={() => handleCopy(item.query)}
                            aria-label={`Copy query ${index}`}
                            className="shrink-0 rounded-md p-1 text-slate-400 transition hover:bg-white hover:text-indigo-600"
                          >
                            {isCopied ? (
                              <Check className="h-4 w-4 text-emerald-600" />
                            ) : (
                              <Copy className="h-4 w-4" />
                            )}
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
