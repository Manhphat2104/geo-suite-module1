import { useQuery, useQueryClient } from "@tanstack/react-query";
import { GitBranch, Loader2, RotateCcw } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { ErrorAlert } from "../shared/components/ErrorAlert";
import { PageHeader } from "../shared/components/PageHeader";
import { StatusBadge } from "../shared/components/StatusBadge";
import {
  FanoutForm,
  FanoutHistory,
  FanoutResult,
  fanoutApi,
  fanoutKeys,
  parseFanoutError,
  presentFanoutError,
  useFanoutById,
  useFanoutGenerate,
  useFanoutHistory,
} from "../features/fanout";
import type {
  FanoutGenerateRequest,
  FanoutParsedError,
} from "../features/fanout";

interface ErrorPanelProps {
  error: FanoutParsedError;
  onOpenFailedRecord: (id: string) => void;
}

function ErrorPanel({ error, onOpenFailedRecord }: ErrorPanelProps) {
  const presentation = presentFanoutError(error);
  const failedId = error.fanoutId;

  return (
    <div className="space-y-3">
      <ErrorAlert title={presentation.title} message={presentation.hint} />

      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
        <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-slate-700">
          {error.code}
        </code>
        {error.status ? <span>HTTP {error.status}</span> : null}
        {error.reason ? (
          <span>
            reason:{" "}
            <code className="font-mono text-slate-700">{error.reason}</code>
          </span>
        ) : null}
      </div>

      {failedId ? (
        <button
          type="button"
          onClick={() => onOpenFailedRecord(failedId)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700"
        >
          <GitBranch className="h-4 w-4" />
          Xem bản ghi lỗi đã lưu
        </button>
      ) : null}
    </div>
  );
}

function ResultSkeleton({ label }: { label: string }) {
  return (
    <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-5">
      <div className="flex items-center gap-2 text-sm text-slate-600">
        <Loader2 className="h-4 w-4 animate-spin" />
        {label}
      </div>
      {Array.from({ length: 6 }).map((_, index) => (
        <div
          key={index}
          className="h-9 animate-pulse rounded-lg bg-slate-100"
        />
      ))}
    </div>
  );
}

function EmptyState() {
  return (
    <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center">
      <GitBranch className="mx-auto h-8 w-8 text-slate-400" />
      <h3 className="mt-3 text-base font-semibold text-slate-900">
        Chưa có kết quả nào
      </h3>
      <p className="mx-auto mt-2 max-w-md text-sm text-slate-600">
        Nhập prompt và topic ở khung bên trái rồi bấm “Sinh fanout”. Kết quả sẽ
        được lưu lại và hiển thị tại đây.
      </p>
    </div>
  );
}

export function FanoutPage() {
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeId = searchParams.get("id");
  const history = useFanoutHistory();

  const pingQuery = useQuery({
    queryKey: fanoutKeys.ping,
    queryFn: () => fanoutApi.ping(),
  });

  const pingStatus = pingQuery.isLoading
    ? "loading"
    : pingQuery.isSuccess && pingQuery.data.status === "ok"
    ? "online"
    : "offline";

  const detailQuery = useFanoutById(activeId);
  const generateMutation = useFanoutGenerate();

  const openResult = (id: string) => {
    setSearchParams({ id });
  };

  const startNew = () => {
    generateMutation.reset();
    setSearchParams({});
  };

  const handleSubmit = (payload: FanoutGenerateRequest) => {
    generateMutation.mutate(payload, {
      onSuccess: (data) => {
        queryClient.setQueryData(fanoutKeys.detail(data.id), data);
        history.record(data);
        openResult(data.id);
      },
      onError: (error, variables) => {
        const parsed = parseFanoutError(error);
        if (parsed.fanoutId) {
          history.recordFailed(parsed.fanoutId, variables.topic);
        }
      },
    });
  };

  const detail = detailQuery.data;
  const generateError = generateMutation.error
    ? parseFanoutError(generateMutation.error)
    : null;
  const detailError = detailQuery.error
    ? parseFanoutError(detailQuery.error)
    : null;

  return (
    <div>
      <PageHeader
        badge="Module 1 — Fanout Query Generation"
        title="Fanout Query Explorer"
        description="Sinh tự động từ 8 đến 15 truy vấn phụ (fanout queries) phân loại theo ý định tìm kiếm."
        actions={<StatusBadge status={pingStatus} label={`API: ${pingStatus}`} />}
      />

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-5">
          <FanoutForm
            isSubmitting={generateMutation.isPending}
            serverFieldErrors={generateError?.fieldErrors ?? {}}
            onSubmit={handleSubmit}
          />

          <FanoutHistory
            items={history.items}
            activeId={activeId}
            onSelect={openResult}
            onRemove={history.remove}
            onClear={history.clear}
          />
        </div>

        <div className="space-y-4 lg:col-span-7">
          {generateMutation.isPending ? (
            <ResultSkeleton label="Đang sinh fanout, có thể mất 10–30 giây..." />
          ) : detail ? (
            <FanoutResult data={detail} onStartNew={startNew} />
          ) : activeId && detailQuery.isLoading ? (
            <ResultSkeleton label="Đang tải kết quả..." />
          ) : detailError ? (
            <div className="space-y-3">
              <ErrorPanel error={detailError} onOpenFailedRecord={openResult} />
              <button
                type="button"
                onClick={startNew}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700"
              >
                <RotateCcw className="h-4 w-4" />
                Quay lại sinh mới
              </button>
            </div>
          ) : generateError ? (
            <ErrorPanel error={generateError} onOpenFailedRecord={openResult} />
          ) : (
            <EmptyState />
          )}
        </div>
      </div>
    </div>
  );
}
