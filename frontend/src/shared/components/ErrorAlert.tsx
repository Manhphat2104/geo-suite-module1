import { AlertCircle } from "lucide-react";

interface ErrorAlertProps {
  title?: string;
  message: string;
}

export function ErrorAlert({
  title = "Đã xảy ra lỗi",
  message,
}: ErrorAlertProps) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
      <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
      <div>
        <h4 className="font-semibold text-rose-900">{title}</h4>
        <p className="mt-0.5 text-rose-700">{message}</p>
      </div>
    </div>
  );
}
