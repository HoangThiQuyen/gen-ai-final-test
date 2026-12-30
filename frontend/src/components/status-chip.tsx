import { cn } from "@/lib/utils";

const STYLES = {
  ready: "bg-ready-bg text-ready",
  processing: "bg-processing-bg text-processing",
  failed: "bg-failed-bg text-failed",
} as const;

/** The only place status colors are used (ready / processing / failed, 403). */
export function StatusChip({
  status,
  children,
}: {
  status: keyof typeof STYLES;
  children: React.ReactNode;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
        STYLES[status],
      )}
    >
      {children}
    </span>
  );
}
