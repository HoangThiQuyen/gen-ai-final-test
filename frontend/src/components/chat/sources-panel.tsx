"use client";

import { useEffect, useRef } from "react";
import Link from "next/link";
import { ExternalLink, FileText } from "lucide-react";
import type { Citation } from "@/lib/api";
import { cn } from "@/lib/utils";

/** Where a citation points: "Trang 4" for PDFs, the section for DOCX/MD/TXT. */
export function where(c: Citation) {
  if (c.page) return `Trang ${c.page}`;
  return c.section ?? "Toàn văn";
}

export function viewerHref(c: Citation) {
  const q = new URLSearchParams({ page: String(c.page ?? 1), hl: c.snippet });
  return `/documents/${c.document_id}?${q}`;
}

/** Right panel: sources of the selected answer. Clicking [n] in the answer highlights card n. */
export function SourcesPanel({
  citations,
  activeN,
  onSelect,
}: {
  citations: Citation[];
  activeN: number | null;
  onSelect: (n: number) => void;
}) {
  const refs = useRef<Record<number, HTMLLIElement | null>>({});
  useEffect(() => {
    if (activeN) refs.current[activeN]?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [activeN]);

  return (
    <aside
      aria-label="Nguồn trích dẫn"
      className="hidden w-96 shrink-0 flex-col border-l bg-card xl:flex animate-in slide-in-from-right-4 fade-in duration-200"
    >
      <div className="border-b px-5 py-4">
        <h2 className="text-sm font-semibold">Nguồn trích dẫn</h2>
        <p className="text-xs text-muted-foreground">
          Bấm số trong câu trả lời để xem đoạn trích tương ứng.
        </p>
      </div>
      {citations.length === 0 ? (
        <div className="flex flex-1 flex-col items-center justify-center gap-2 px-8 text-center">
          <FileText className="size-8 text-muted-foreground/60" aria-hidden />
          <p className="text-sm text-muted-foreground">
            Nguồn của câu trả lời sẽ hiện ở đây, kèm số trang hoặc mục.
          </p>
        </div>
      ) : (
        <ul className="flex-1 space-y-3 overflow-y-auto p-4">
          {citations.map((c) => (
            <li
              key={c.n}
              ref={(el) => {
                refs.current[c.n] = el;
              }}
            >
              <SourceCard c={c} active={activeN === c.n} onSelect={onSelect} />
            </li>
          ))}
        </ul>
      )}
    </aside>
  );
}

export function SourceCard({
  c,
  active,
  onSelect,
}: {
  c: Citation;
  active: boolean;
  onSelect: (n: number) => void;
}) {
  return (
    <div
      onClick={() => onSelect(c.n)}
      className={cn(
        "cursor-pointer rounded-lg border bg-card p-3 transition-all duration-200",
        active ? "border-primary shadow-sm" : "hover:border-primary/50",
      )}
    >
      <div className="flex items-start gap-2">
        <span className="inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-primary px-1.5 text-xs font-semibold text-primary-foreground">
          {c.n}
        </span>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium" title={c.title}>
            {c.title}
          </p>
          <p className="text-xs text-muted-foreground">
            {c.code} · v{c.version} · {where(c)}
          </p>
        </div>
      </div>
      <p
        className={cn(
          "mt-2 line-clamp-4 rounded-md px-2 py-1.5 text-xs leading-relaxed transition-colors duration-200",
          active ? "bg-secondary text-secondary-foreground" : "bg-muted text-muted-foreground",
        )}
      >
        {c.snippet}…
      </p>
      <Link
        href={viewerHref(c)}
        onClick={(e) => e.stopPropagation()}
        className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-ring"
      >
        Mở tài liệu <ExternalLink className="size-3" aria-hidden />
      </Link>
    </div>
  );
}
