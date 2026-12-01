import { useState } from "react";
import type { FormEvent } from "react";
import { Loader2, Sparkles } from "lucide-react";
import {
  FORM_EXAMPLES,
  PROMPT_MAX_LENGTH,
  TOPIC_MAX_LENGTH,
} from "../constants";
import type {
  FanoutFieldErrors,
  FanoutFieldName,
  FanoutGenerateRequest,
} from "../types/fanout.types";

interface FanoutFormProps {
  isSubmitting: boolean;
  serverFieldErrors: FanoutFieldErrors;
  onSubmit: (payload: FanoutGenerateRequest) => void;
}

function validateForm(values: {
  prompt: string;
  topic: string;
}): FanoutFieldErrors {
  const errors: FanoutFieldErrors = {};

  if (!values.prompt.trim()) {
    errors.prompt = "Prompt không được để trống hoặc chỉ có khoảng trắng.";
  } else if (values.prompt.length > PROMPT_MAX_LENGTH) {
    errors.prompt = `Prompt tối đa ${PROMPT_MAX_LENGTH} ký tự (hiện ${values.prompt.length}).`;
  }

  if (!values.topic.trim()) {
    errors.topic = "Topic không được để trống hoặc chỉ có khoảng trắng.";
  } else if (values.topic.length > TOPIC_MAX_LENGTH) {
    errors.topic = `Topic tối đa ${TOPIC_MAX_LENGTH} ký tự (hiện ${values.topic.length}).`;
  }

  return errors;
}

export function FanoutForm({
  isSubmitting,
  serverFieldErrors,
  onSubmit,
}: FanoutFormProps) {
  const [prompt, setPrompt] = useState("");
  const [topic, setTopic] = useState("");
  const [optimizePrompt, setOptimizePrompt] = useState("");
  const [errors, setErrors] = useState<FanoutFieldErrors>({});
  const [dismissed, setDismissed] = useState<FanoutFieldName[]>([]);

  const errorOf = (field: FanoutFieldName) => {
    if (dismissed.includes(field)) {
      return undefined;
    }
    return errors[field] ?? serverFieldErrors[field];
  };

  const dismissError = (field: FanoutFieldName) => {
    setDismissed((previous) =>
      previous.includes(field) ? previous : [...previous, field]
    );
  };

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (isSubmitting) {
      return;
    }

    const nextErrors = validateForm({ prompt, topic });
    setErrors(nextErrors);
    setDismissed([]);

    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    const payload: FanoutGenerateRequest = { prompt, topic };
    if (optimizePrompt.trim()) {
      payload.optimize_prompt = optimizePrompt;
    }

    onSubmit(payload);
  };

  const applyExample = (example: { prompt: string; topic: string }) => {
    setPrompt(example.prompt);
    setTopic(example.topic);
    setErrors({});
    setDismissed(["prompt", "topic"]);
  };

  const promptError = errorOf("prompt");
  const topicError = errorOf("topic");
  const optimizeError = errorOf("optimize_prompt");

  return (
    <form
      onSubmit={handleSubmit}
      noValidate
      className="rounded-xl border border-slate-200 bg-white p-5"
    >
      <h2 className="text-base font-semibold text-slate-900">
        Sinh fanout query
      </h2>
      <p className="mt-1 text-sm text-slate-600">
        Nhập prompt và topic, hệ thống sẽ sinh 8–15 truy vấn phân loại theo ý
        định tìm kiếm.
      </p>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <span className="text-xs font-medium text-slate-500">Ví dụ:</span>
        {FORM_EXAMPLES.map((example) => (
          <button
            key={example.label}
            type="button"
            onClick={() => applyExample(example)}
            disabled={isSubmitting}
            className="rounded-full border border-slate-300 px-2.5 py-0.5 text-xs font-medium text-slate-600 transition hover:border-indigo-300 hover:text-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {example.label}
          </button>
        ))}
      </div>

      <div className="mt-4">
        <div className="flex items-baseline justify-between gap-2">
          <label
            htmlFor="fanout-prompt"
            className="text-sm font-medium text-slate-800"
          >
            Prompt <span className="text-rose-600">*</span>
          </label>
          <span
            className={`font-mono text-xs ${
              prompt.length > PROMPT_MAX_LENGTH
                ? "text-rose-600"
                : "text-slate-500"
            }`}
          >
            {prompt.length}/{PROMPT_MAX_LENGTH}
          </span>
        </div>
        <textarea
          id="fanout-prompt"
          rows={5}
          value={prompt}
          onChange={(event) => {
            setPrompt(event.target.value);
            dismissError("prompt");
          }}
          disabled={isSubmitting}
          aria-invalid={Boolean(promptError)}
          aria-describedby={promptError ? "fanout-prompt-error" : undefined}
          placeholder="Ví dụ: Gợi ý lịch trình du lịch Đà Nẵng 3 ngày cho gia đình có trẻ nhỏ."
          className={`mt-1 w-full rounded-lg border px-3 py-2 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:ring-2 disabled:bg-slate-50 ${
            promptError
              ? "border-rose-400 focus:border-rose-400 focus:ring-rose-500/20"
              : "border-slate-300 focus:border-indigo-400 focus:ring-indigo-500/20"
          }`}
        />
        {promptError ? (
          <p id="fanout-prompt-error" className="mt-1 text-xs text-rose-600">
            {promptError}
          </p>
        ) : null}
      </div>

      <div className="mt-4">
        <div className="flex items-baseline justify-between gap-2">
          <label
            htmlFor="fanout-topic"
            className="text-sm font-medium text-slate-800"
          >
            Topic <span className="text-rose-600">*</span>
          </label>
          <span
            className={`font-mono text-xs ${
              topic.length > TOPIC_MAX_LENGTH
                ? "text-rose-600"
                : "text-slate-500"
            }`}
          >
            {topic.length}/{TOPIC_MAX_LENGTH}
          </span>
        </div>
        <input
          id="fanout-topic"
          type="text"
          value={topic}
          onChange={(event) => {
            setTopic(event.target.value);
            dismissError("topic");
          }}
          disabled={isSubmitting}
          aria-invalid={Boolean(topicError)}
          aria-describedby={topicError ? "fanout-topic-error" : undefined}
          placeholder="Ví dụ: Du lịch Đà Nẵng"
          className={`mt-1 w-full rounded-lg border px-3 py-2 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:ring-2 disabled:bg-slate-50 ${
            topicError
              ? "border-rose-400 focus:border-rose-400 focus:ring-rose-500/20"
              : "border-slate-300 focus:border-indigo-400 focus:ring-indigo-500/20"
          }`}
        />
        {topicError ? (
          <p id="fanout-topic-error" className="mt-1 text-xs text-rose-600">
            {topicError}
          </p>
        ) : null}
      </div>

      <details className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-3">
        <summary className="cursor-pointer text-sm font-medium text-slate-700">
          Tùy chọn nâng cao — optimize_prompt
        </summary>
        <div className="mt-3">
          <label
            htmlFor="fanout-optimize-prompt"
            className="text-sm font-medium text-slate-800"
          >
            Chỉ dẫn bổ sung
          </label>
          <textarea
            id="fanout-optimize-prompt"
            rows={2}
            value={optimizePrompt}
            onChange={(event) => {
              setOptimizePrompt(event.target.value);
              dismissError("optimize_prompt");
            }}
            disabled={isSubmitting}
            aria-invalid={Boolean(optimizeError)}
            aria-describedby={
              optimizeError ? "fanout-optimize-prompt-error" : undefined
            }
            placeholder="Ví dụ: ưu tiên câu hỏi dạng so sánh, giữ giọng văn thân thiện."
            className={`mt-1 w-full rounded-lg border px-3 py-2 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:ring-2 disabled:bg-slate-50 ${
              optimizeError
                ? "border-rose-400 focus:border-rose-400 focus:ring-rose-500/20"
                : "border-slate-300 focus:border-indigo-400 focus:ring-indigo-500/20"
            }`}
          />
          {optimizeError ? (
            <p
              id="fanout-optimize-prompt-error"
              className="mt-1 text-xs text-rose-600"
            >
              {optimizeError}
            </p>
          ) : (
            <p className="mt-1 text-xs text-slate-500">
              Để trống nghĩa là trường này không được gửi lên backend.
            </p>
          )}
        </div>
      </details>

      <div className="mt-5 flex flex-wrap items-center gap-3">
        <button
          type="submit"
          disabled={isSubmitting}
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-indigo-400"
        >
          {isSubmitting ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Sparkles className="h-4 w-4" />
          )}
          {isSubmitting ? "Đang sinh fanout..." : "Sinh fanout"}
        </button>

        {isSubmitting ? (
          <span className="text-xs text-slate-500">
            Quá trình này có thể mất 10–30 giây.
          </span>
        ) : null}
      </div>
    </form>
  );
}
