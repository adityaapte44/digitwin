import { cn } from "@/lib/utils";

interface StatTileProps {
  label: string;
  value: string;
  unit?: string;
  tone?: "default" | "success" | "warning" | "danger";
}

const TONE_CLASSES: Record<NonNullable<StatTileProps["tone"]>, string> = {
  default: "text-foreground",
  success: "text-success",
  warning: "text-warning",
  danger: "text-danger",
};

export function StatTile({ label, value, unit, tone = "default" }: StatTileProps) {
  return (
    <div className="rounded-[8px] border border-panel-border bg-panel p-4">
      <div className="text-xs uppercase tracking-wide text-muted">{label}</div>
      <div className={cn("telemetry mt-1 text-2xl font-semibold", TONE_CLASSES[tone])}>
        {value}
        {unit && <span className="ml-1 text-sm text-muted">{unit}</span>}
      </div>
    </div>
  );
}
