import type { FanoutIntent, FanoutStatus } from "./types/fanout.types";

export const PROMPT_MAX_LENGTH = 1000;
export const TOPIC_MAX_LENGTH = 200;

export const MIN_QUERY_TARGET = 8;
export const MAX_QUERY_TARGET = 15;

export const HISTORY_STORAGE_KEY = "geo-suite:fanout:history";
export const HISTORY_LIMIT = 20;

export const INTENT_ORDER: FanoutIntent[] = [
  "definition",
  "how_to",
  "comparison",
  "price_cost",
  "alternatives",
  "pros_cons_review",
  "local_context",
  "trend_latest",
  "other",
];

interface IntentMeta {
  label: string;
  badgeClass: string;
}

export const INTENT_META: Record<FanoutIntent, IntentMeta> = {
  definition: {
    label: "Định nghĩa / Khái niệm",
    badgeClass: "bg-indigo-50 text-indigo-700 ring-indigo-600/20",
  },
  how_to: {
    label: "Cách làm / Hướng dẫn",
    badgeClass: "bg-sky-50 text-sky-700 ring-sky-600/20",
  },
  comparison: {
    label: "So sánh",
    badgeClass: "bg-violet-50 text-violet-700 ring-violet-600/20",
  },
  price_cost: {
    label: "Giá / Chi phí",
    badgeClass: "bg-amber-50 text-amber-700 ring-amber-600/20",
  },
  alternatives: {
    label: "Lựa chọn thay thế",
    badgeClass: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  },
  pros_cons_review: {
    label: "Ưu nhược điểm / Đánh giá",
    badgeClass: "bg-rose-50 text-rose-700 ring-rose-600/20",
  },
  local_context: {
    label: "Bối cảnh địa phương",
    badgeClass: "bg-teal-50 text-teal-700 ring-teal-600/20",
  },
  trend_latest: {
    label: "Xu hướng / Mới nhất",
    badgeClass: "bg-orange-50 text-orange-700 ring-orange-600/20",
  },
  other: {
    label: "Khác",
    badgeClass: "bg-slate-100 text-slate-700 ring-slate-500/20",
  },
};

interface StatusMeta {
  label: string;
  badgeClass: string;
  hint: string;
}

export const STATUS_META: Record<FanoutStatus, StatusMeta> = {
  success: {
    label: "Đủ số lượng",
    badgeClass: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
    hint: "Số query đạt mức tối thiểu.",
  },
  partial: {
    label: "Thiếu query",
    badgeClass: "bg-amber-50 text-amber-700 ring-amber-600/20",
    hint: "Đã retry nhưng vẫn thiếu query so với mức tối thiểu.",
  },
  failed: {
    label: "Thất bại",
    badgeClass: "bg-rose-50 text-rose-700 ring-rose-600/20",
    hint: "LLM không trả về kết quả hợp lệ, bản ghi vẫn được lưu để truy vết.",
  },
};

export const FORM_EXAMPLES: Array<{ label: string; prompt: string; topic: string }> = [
  {
    label: "Du lịch",
    prompt: "Gợi ý lịch trình du lịch Đà Nẵng 3 ngày cho gia đình có trẻ nhỏ.",
    topic: "Du lịch Đà Nẵng",
  },
  {
    label: "SaaS",
    prompt: "So sánh các phần mềm quản lý dự án cho nhóm 10 người.",
    topic: "Phần mềm quản lý dự án",
  },
  {
    label: "Học tập",
    prompt: "Lộ trình tự học lập trình Python cho người mới bắt đầu.",
    topic: "Tự học Python",
  },
];
