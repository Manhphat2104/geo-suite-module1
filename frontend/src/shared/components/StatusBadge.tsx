import { CheckCircle2, Clock, XCircle } from "lucide-react";

interface StatusBadgeProps {
  status: "online" | "offline" | "loading";
  label?: string;
}

export function StatusBadge({ status, label }: StatusBadgeProps) {
  if (status === "loading") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-700 ring-1 ring-amber-600/20">
        <Clock className="h-3.5 w-3.5" />
        {label ?? "Checking..."}
      </span>
    );
  }

  if (status === "online") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700 ring-1 ring-emerald-600/20">
        <CheckCircle2 className="h-3.5 w-3.5" />
        {label ?? "Online"}
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-medium text-rose-700 ring-1 ring-rose-600/20">
      <XCircle className="h-3.5 w-3.5" />
      {label ?? "Offline"}
    </span>
  );
}
