import axios, { AxiosError } from "axios";
import type { ApiErrorEnvelope } from "../types/api";

/**
 * Base URL cho GEO Suite Backend API.
 * Đọc từ biến môi trường VITE_API_BASE_URL (mặc định: http://localhost:8000).
 */
export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const httpClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 35000,
  headers: {
    "Content-Type": "application/json",
  },
});

httpClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorEnvelope>) => {
    const backendMessage = error.response?.data?.error?.message;
    if (backendMessage) {
      error.message = backendMessage;
    }
    return Promise.reject(error);
  }
);

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError<ApiErrorEnvelope>(error)) {
    return (
      error.response?.data?.error?.message ||
      error.message ||
      "Đã xảy ra lỗi khi kết nối tới máy chủ."
    );
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "Đã xảy ra lỗi không xác định.";
}
