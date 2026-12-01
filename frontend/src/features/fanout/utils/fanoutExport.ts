import { INTENT_META } from "../constants";
import type { FanoutQueryItem } from "../types/fanout.types";

function escapeCsvCell(value: string): string {
  if (/[",\r\n]/.test(value)) {
    return `"${value.replace(/"/g, '""')}"`;
  }
  return value;
}

function slugify(value: string): string {
  const normalized = value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");

  return normalized.slice(0, 40) || "fanout";
}

export function buildPlainText(
  topic: string,
  queries: FanoutQueryItem[]
): string {
  const lines = [`Chủ đề: ${topic}`, `Số query: ${queries.length}`, ""];

  queries.forEach((item, index) => {
    const label = INTENT_META[item.intent]?.label ?? item.intent;
    lines.push(`${index + 1}. ${item.query} [${label}]`);
  });

  return lines.join("\n");
}

export function buildJsonExport(
  topic: string,
  queries: FanoutQueryItem[],
  generatedAt: string
): string {
  return JSON.stringify(
    {
      topic,
      generated_at: generatedAt,
      total: queries.length,
      fanout_queries: queries,
    },
    null,
    2
  );
}

export function buildCsvExport(queries: FanoutQueryItem[]): string {
  const header = ["STT", "Truy vấn", "Intent", "Nhóm intent"];
  const rows = queries.map((item, index) => [
    String(index + 1),
    item.query,
    item.intent,
    INTENT_META[item.intent]?.label ?? item.intent,
  ]);

  return [header, ...rows]
    .map((row) => row.map(escapeCsvCell).join(","))
    .join("\r\n");
}

export function buildFileName(
  topic: string,
  id: string,
  extension: string
): string {
  return `fanout-${slugify(topic)}-${id.slice(0, 8)}.${extension}`;
}

export function downloadFile(
  filename: string,
  content: string,
  mimeType: string
): void {
  const blob = new Blob([content], { type: `${mimeType};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

export function downloadCsv(filename: string, csv: string): void {
  downloadFile(filename, `\uFEFF${csv}`, "text/csv");
}

export async function copyToClipboard(text: string): Promise<boolean> {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return true;
    }

    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.style.position = "fixed";
    textarea.style.top = "-1000px";
    textarea.style.opacity = "0";
    document.body.appendChild(textarea);
    textarea.select();
    const copied = document.execCommand("copy");
    document.body.removeChild(textarea);

    return copied;
  } catch {
    return false;
  }
}
