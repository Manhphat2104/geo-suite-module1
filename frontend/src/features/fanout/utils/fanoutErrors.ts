import axios from "axios";
import { PROMPT_MAX_LENGTH, TOPIC_MAX_LENGTH } from "../constants";
import type {
  FanoutErrorDetails,
  FanoutFieldErrors,
  FanoutFieldName,
  FanoutParsedError,
  FanoutValidationIssue,
} from "../types/fanout.types";

const FIELD_LABELS: Record<FanoutFieldName, string> = {
  prompt: "Prompt",
  topic: "Topic",
  optimize_prompt: "Chỉ dẫn bổ sung",
};

const FIELD_MAX_LENGTH: Partial<Record<FanoutFieldName, number>> = {
  prompt: PROMPT_MAX_LENGTH,
  topic: TOPIC_MAX_LENGTH,
};

function toFieldName(rawField?: string): FanoutFieldName | null {
  if (!rawField) {
    return null;
  }

  const last = rawField.split(".").pop();

  if (last === "prompt" || last === "topic" || last === "optimize_prompt") {
    return last;
  }

  return null;
}

function translateIssue(
  issue: FanoutValidationIssue,
  field: FanoutFieldName | null
): string {
  const label = field ? FIELD_LABELS[field] : "Dữ liệu";

  switch (issue.type) {
    case "missing":
      return `${label} là trường bắt buộc.`;
    case "string_too_short":
      return `${label} không được để trống.`;
    case "string_too_long": {
      const maxLength = field ? FIELD_MAX_LENGTH[field] : undefined;
      return maxLength
        ? `${label} tối đa ${maxLength} ký tự.`
        : `${label} vượt quá độ dài cho phép.`;
    }
    case "value_error":
      return `${label} không được để trống hoặc chỉ có khoảng trắng.`;
    case "uuid_parsing":
    case "uuid_type":
      return "ID không đúng định dạng UUID.";
    default:
      return issue.message ? `${label}: ${issue.message}` : `${label} không hợp lệ.`;
  }
}

function buildFieldErrors(issues: FanoutValidationIssue[]): FanoutFieldErrors {
  const fieldErrors: FanoutFieldErrors = {};

  for (const issue of issues) {
    const field = toFieldName(issue.field);
    if (field && !fieldErrors[field]) {
      fieldErrors[field] = translateIssue(issue, field);
    }
  }

  return fieldErrors;
}

export function parseFanoutError(error: unknown): FanoutParsedError {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status;
    const payload = error.response?.data?.error;

    if (!payload) {
      if (error.code === "ECONNABORTED" || error.code === "ETIMEDOUT") {
        return {
          code: "CLIENT_TIMEOUT",
          message: "Yêu cầu vượt quá thời gian chờ của trình duyệt.",
          isNetworkError: false,
          details: {},
          fieldErrors: {},
        };
      }

      return {
        code: "NETWORK_ERROR",
        message: "Không kết nối được tới backend.",
        isNetworkError: true,
        details: {},
        fieldErrors: {},
      };
    }

    const details = (payload.details ?? {}) as FanoutErrorDetails;
    const issues = Array.isArray(details.errors) ? details.errors : [];

    return {
      code: payload.code ?? "UNKNOWN_ERROR",
      message: payload.message ?? "Đã xảy ra lỗi khi gọi API.",
      status,
      details,
      fieldErrors: buildFieldErrors(issues),
      fanoutId: details.fanout_id,
      reason: details.reason,
      isNetworkError: false,
    };
  }

  return {
    code: "UNKNOWN_ERROR",
    message: "Đã xảy ra lỗi không xác định.",
    isNetworkError: false,
    details: {},
    fieldErrors: {},
  };
}

export interface FanoutErrorPresentation {
  title: string;
  hint: string;
}

function describeUnavailableReason(reason?: string): string {
  switch (reason) {
    case "GEMINI_API_KEY_MISSING":
      return "Backend chưa cấu hình GEMINI_API_KEY.";
    case "GEMINI_API_KEY_INVALID":
      return "GEMINI_API_KEY không hợp lệ hoặc đã bị thu hồi.";
    case "RATE_LIMITED":
      return "Đang bị giới hạn tần suất gọi Gemini, chờ khoảng 1 phút rồi thử lại.";
    default:
      return "Dịch vụ LLM tạm thời không khả dụng.";
  }
}

export function presentFanoutError(
  error: FanoutParsedError
): FanoutErrorPresentation {
  switch (error.code) {
    case "NETWORK_ERROR":
      return {
        title: "Không kết nối được backend",
        hint: "Kiểm tra backend đang chạy tại http://localhost:8000 rồi thử lại.",
      };
    case "CLIENT_TIMEOUT":
      return {
        title: "Máy chủ phản hồi quá lâu",
        hint: "Quá trình sinh fanout có thể vẫn đang chạy. Thử mở lại kết quả sau ít phút.",
      };
    case "VALIDATION_ERROR": {
      const hasFieldErrors = Object.keys(error.fieldErrors).length > 0;

      return hasFieldErrors
        ? {
            title: "Dữ liệu đầu vào không hợp lệ",
            hint: "Kiểm tra lại các trường được đánh dấu đỏ.",
          }
        : {
            title: "Tham số không hợp lệ",
            hint: "ID trên đường dẫn không đúng định dạng UUID.",
          };
    }
    case "FANOUT_NOT_FOUND":
      return {
        title: "Không tìm thấy bản ghi",
        hint: "ID này không tồn tại trong hệ thống. Chọn lại từ danh sách kết quả gần đây.",
      };
    case "LLM_TIMEOUT":
      return {
        title: "LLM không phản hồi",
        hint: "Gemini vượt quá thời gian cho phép (30 giây). Thử lại với prompt ngắn hơn.",
      };
    case "LLM_UNAVAILABLE":
      return {
        title: "LLM chưa sẵn sàng",
        hint: describeUnavailableReason(error.reason),
      };
    case "LLM_OUTPUT_INVALID":
      return {
        title: "LLM trả về dữ liệu không hợp lệ",
        hint:
          "Bản ghi lỗi đã được lưu để truy vết, bấm vào nút bên dưới để xem chi tiết.",
      };
    case "LLM_PROVIDER_ERROR":
      return {
        title: "Nhà cung cấp LLM gặp lỗi",
        hint: "Thử lại sau ít phút.",
      };
    case "INTERNAL_SERVER_ERROR":
      return {
        title: "Lỗi hệ thống phía backend",
        hint: "Xem log backend để biết chi tiết.",
      };
    default:
      return {
        title: "Đã xảy ra lỗi",
        hint: error.message,
      };
  }
}
