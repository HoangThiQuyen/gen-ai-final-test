"use client";

import { cn } from "@/lib/utils";

/** Answer text with every [n] turned into a clickable citation chip (accent colour). */
export function AnswerText({
  text,
  activeN,
  onCite,
}: {
  text: string;
  activeN?: number | null;
  onCite: (n: number) => void;
}) {
  const parts = text.split(/(\[\d{1,3}\])/g);
  return (
    <p className="whitespace-pre-wrap leading-relaxed">
      {parts.map((part, i) => {
        const m = part.match(/^\[(\d{1,3})\]$/);
        if (!m) return <span key={i}>{part}</span>;
        const n = Number(m[1]);
        return (
          <button
            key={i}
            type="button"
            onClick={() => onCite(n)}
            aria-label={`Xem nguồn ${n}`}
            className={cn(
              "mx-0.5 inline-flex h-5 min-w-5 -translate-y-px items-center justify-center rounded-full px-1.5 align-middle text-xs font-semibold",
              "bg-primary text-primary-foreground transition-all duration-150 hover:bg-primary/85",
              "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
              activeN === n && "ring-2 ring-primary/40 ring-offset-1",
            )}
          >
            {n}
          </button>
        );
      })}
    </p>
  );
}
