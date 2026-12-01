import { useState } from "react";
import type { FormEvent } from "react";
import { ArrowRight, History, Trash2, X } from "lucide-react";
import type { FanoutHistoryItem } from "../types/fanout.types";
import { extractFanoutId } from "../utils/fanoutHistory";
import { formatRelative } from "../utils/format";
import { FanoutStatusBadge } from "./FanoutStatusBadge";

interface FanoutHistoryProps {
  items: FanoutHistoryItem[];
  activeId: string | null;
  onSelect: (id: string) => void;
  onRemove: (id: string) => void;
  onClear: () => void;
}

export function FanoutHistory({
  items,
  activeId,
  onSelect,
  onRemove,
  onClear,
}: FanoutHistoryProps) {
  const [pasteValue, setPasteValue] = useState("");
  const [pasteError, setPasteError] = useState<string | null>(null);

  const handlePasteSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    const id = extractFanoutId(pasteValue);
    if (!id) {
      setPasteError("Chưa tìm thấy UUID hợp lệ trong nội dung đã dán.");
      return;
    }

    setPasteError(null);
    setPasteValue("");
    onSelect(id);
  };

  const handleClear = () => {
    if (window.confirm("Xóa toàn bộ lịch sử kết quả trên máy này?")) {
      onClear();
    }
  };

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <History className="h-4 w-4 text-slate-500" />
            Kết quả gần đây
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            Lưu trên trình duyệt này, không đồng bộ giữa các máy.
          </p>
        </div>

        {items.length > 0 ? (
          <button
            type="button"
            onClick={handleClear}
            className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-slate-500 transition hover:bg-rose-50 hover:text-rose-600"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Xóa hết
          </button>
        ) : null}
      </div>

      {items.length === 0 ? (
        <p className="mt-4 rounded-lg border border-dashed border-slate-300 p-4 text-center text-xs text-slate-500">
          Chưa có kết quả nào. Sinh fanout đầu tiên để bắt đầu.
        </p>
      ) : (
        <ul className="mt-4 space-y-2">
          {items.map((item) => {
            const isActive = item.id === activeId;

            return (
              <li key={item.id}>
                <div
                  className={`flex items-center gap-2 rounded-lg border px-3 py-2 transition ${
                    isActive
                      ? "border-indigo-300 bg-indigo-50"
                      : "border-slate-200 bg-white hover:bg-slate-50"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => onSelect(item.id)}
                    className="flex min-w-0 flex-1 items-center gap-2 text-left"
                  >
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-medium text-slate-900">
                        {item.topic}
                      </span>
                      <span className="mt-0.5 block text-xs text-slate-500">
                        {formatRelative(item.generatedAt)} · {item.count} query
                      </span>
                    </span>
                    <FanoutStatusBadge status={item.status} compact />
                  </button>

                  <button
                    type="button"
                    onClick={() => onRemove(item.id)}
                    aria-label={`Xóa ${item.topic} khỏi lịch sử`}
                    className="shrink-0 rounded p-1 text-slate-400 transition hover:bg-white hover:text-rose-600"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      <details className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-3">
        <summary className="cursor-pointer text-sm font-medium text-slate-700">
          Dán ID hoặc link có sẵn
        </summary>

        <form onSubmit={handlePasteSubmit} className="mt-3 flex gap-2">
          <input
            type="text"
            value={pasteValue}
            onChange={(event) => {
              setPasteValue(event.target.value);
              setPasteError(null);
            }}
            placeholder="f47ac10b-58cc-4372-a567-0e02b2c3d479"
            aria-label="Dán ID hoặc link kết quả"
            aria-invalid={Boolean(pasteError)}
            className={`min-w-0 flex-1 rounded-lg border px-3 py-1.5 font-mono text-xs text-slate-900 outline-none transition placeholder:text-slate-400 focus:ring-2 ${
              pasteError
                ? "border-rose-400 focus:border-rose-400 focus:ring-rose-500/20"
                : "border-slate-300 focus:border-indigo-400 focus:ring-indigo-500/20"
            }`}
          />
          <button
            type="submit"
            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700"
          >
            Mở
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </form>

        {pasteError ? (
          <p className="mt-1 text-xs text-rose-600">{pasteError}</p>
        ) : (
          <p className="mt-1 text-xs text-slate-500">
            Chấp nhận cả UUID lẫn URL đầy đủ của trang kết quả.
          </p>
        )}
      </details>
    </section>
  );
}
