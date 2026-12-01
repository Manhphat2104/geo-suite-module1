import { INTENT_META } from "../constants";
import type { FanoutIntent } from "../types/fanout.types";

interface IntentBadgeProps {
  intent: FanoutIntent;
}

export function IntentBadge({ intent }: IntentBadgeProps) {
  const meta = INTENT_META[intent] ?? INTENT_META.other;

  return (
    <span
      className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${meta.badgeClass}`}
    >
      {meta.label}
    </span>
  );
}
