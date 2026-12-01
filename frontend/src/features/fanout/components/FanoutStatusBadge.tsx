import { AlertTriangle, CheckCircle2, XCircle } from "lucide-react";
import { STATUS_META } from "../constants";
import type { FanoutStatus } from "../types/fanout.types";

const STATUS_ICONS = {
  success: CheckCircle2,
  partial: AlertTriangle,
  failed: XCircle,
} as const;

interface FanoutStatusBadgeProps {
  status: FanoutStatus;
  compact?: boolean;
}

export function FanoutStatusBadge({
  status,
  compact = false,
}: FanoutStatusBadgeProps) {
  const meta = STATUS_META[status];
  const Icon = STATUS_ICONS[status];

  return (
    <span
      title={meta.hint}
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${meta.badgeClass}`}
    >
      <Icon className="h-3.5 w-3.5" />
      {compact ? null : meta.label}
    </span>
  );
}
