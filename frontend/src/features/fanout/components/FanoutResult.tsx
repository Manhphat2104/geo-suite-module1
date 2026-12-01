import { useEffect, useState } from "react";
import { AlertTriangle, Check, Copy, Download, FileJson, Plus } from "lucide-react";
import { MAX_QUERY_TARGET, MIN_QUERY_TARGET } from "../constants";
import type { FanoutResponse } from "../types/fanout.types";
import {
  buildCsvExport,
  buildFileName,
  buildJsonExport,
  buildPlainText,
  copyToClipboard,
  downloadCsv,
  downloadFile,
} from "../utils/fanoutExport";
import { formatDateTime } from "../utils/format";
import { FanoutQueryList } from "./FanoutQueryList";
import { FanoutStatusBadge } from "./FanoutStatusBadge";

interface FanoutResultProps {
  data: FanoutResponse;
  onStartNew: () => void;
}

export function FanoutResult({ data, onStartNew }: FanoutResultProps) {
  const [copiedAll, setCopiedAll] = useState(false);
  const [copiedId, setCopiedId] = useState(false);

  useEffect(() => {
    if (!copiedAll && !copiedId) {
      return;
    }

    const timer = window.setTimeout(() => {
      setCopiedAll(false);
      setCopiedId(false);
    }, 2000);

    return () => window.clearTimeout(timer);
  }, [copiedAll, copiedId]);

  const count = data.fanout_queries.length;

  const handleCopyAll = async () => {
    const copied = await copyToClipboard(
      buildPlainText(data.topic, data.fanout_queries)
    );
    if (copied) {
      setCopiedAll(true);
    }
  };

  const handleCopyId = async () => {
    const copied = await copyToClipboard(data.id);
    if (copied) {
      setCopiedId(true);
    }
  };

  const handleDownloadJson = () => {
    downloadFile(
      buildFileName(data.topic, data.id, "json"),
      buildJsonExport(data.topic, data.fanout_queries, data.generated_at),
      "application/json"
    );
  };

  const handleDownloadCsv = () => {
    downloadCsv(
      buildFileName(data.topic, data.id, "csv"),
      buildCsvExport(data.fanout_queries)
    );
  };

  return (
    <div className="space-y-4">
      <section className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-lg font-semibold text-slate-900">
                {data.topic}
              </h2>
              <FanoutStatusBadge status={data.status} />
            </div>
            <p className="mt-1 text-sm text-slate-600">
              {count} query · mục tiêu {MIN_QUERY_TARGET}–{MAX_QUERY_TARGET}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={handleCopyAll}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700"
            >
              {copiedAll ? (
                <Check className="h-4 w-4 text-emerald-600" />
              ) : (
                <Copy className="h-4 w-4" />
              )}
              {copiedAll ? "Đã copy" : "Copy tất cả"}
            </button>

            <button
              type="button"
              onClick={handleDownloadJson}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700"
            >
              <FileJson className="h-4 w-4" />
              JSON
            </button>

            <button
              type="button"
              onClick={handleDownloadCsv}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700"
            >
              <Download className="h-4 w-4" />
              CSV
            </button>
          </div>
        </div>

        <dl className="mt-4 grid gap-3 border-t border-slate-100 pt-4 text-sm sm:grid-cols-2">
          <div>
            <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
              Mã kết quả
            </dt>
            <dd className="mt-0.5 flex items-center gap-2">
              <code
                title={data.id}
                className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-xs text-slate-700"
              >
                {data.id.slice(0, 8)}…
              </code>
              <button
                type="button"
                onClick={handleCopyId}
                aria-label="Copy mã kết quả đầy đủ"
                className="rounded p-1 text-slate-400 transition hover:bg-slate-100 hover:text-indigo-600"
              >
                {copiedId ? (
                  <Check className="h-3.5 w-3.5 text-emerald-600" />
                ) : (
                  <Copy className="h-3.5 w-3.5" />
                )}
              </button>
            </dd>
          </div>

          <div>
            <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
              Thời điểm sinh
            </dt>
            <dd className="mt-0.5 text-slate-800">
              {formatDateTime(data.generated_at)}
            </dd>
          </div>

          <div>
            <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
              Model
            </dt>
            <dd className="mt-0.5 font-mono text-xs text-slate-800">
              {data.model_used ?? "—"}
            </dd>
          </div>

          <div>
            <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
              Phiên bản prompt
            </dt>
            <dd className="mt-0.5 font-mono text-xs text-slate-800">
              {data.prompt_version}
            </dd>
          </div>
        </dl>
      </section>

      {data.status === "partial" ? (
        <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
          <div>
            <h4 className="font-semibold text-amber-900">
              Kết quả chưa đạt mức tối thiểu
            </h4>
            <p className="mt-0.5 text-amber-700">
              Chỉ sinh được {count}/{MIN_QUERY_TARGET} query sau khi loại trùng và
              lọc lạc đề. Hệ thống đã retry một lần nhưng vẫn thiếu.
            </p>
          </div>
        </div>
      ) : null}

      {data.status === "failed" ? (
        <div className="flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
          <div>
            <h4 className="font-semibold text-rose-900">Lần sinh này thất bại</h4>
            <p className="mt-0.5 text-rose-700">
              LLM không trả về kết quả hợp lệ. Bản ghi vẫn được lưu kèm output
              thô để truy vết.
            </p>
          </div>
        </div>
      ) : null}

      {data.status === "failed" && count === 0 ? null : (
        <FanoutQueryList queries={data.fanout_queries} />
      )}

      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={onStartNew}
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-sm font-medium text-white transition hover:bg-slate-800"
        >
          <Plus className="h-4 w-4" />
          Sinh fanout mới
        </button>
      </div>
    </div>
  );
}
