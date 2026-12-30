"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { ArrowLeft, ChevronLeft, ChevronRight, Download, FileX, Lock } from "lucide-react";
import { StatusChip } from "@/components/status-chip";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api, ApiError, type PageView } from "@/lib/api";
import { cn } from "@/lib/utils";

const FORCE = {
  current: { status: "ready", label: "Đang hiệu lực" },
  expired: { status: "failed", label: "Đã hết hiệu lực" },
  future: { status: "processing", label: "Chưa đến ngày hiệu lực" },
} as const;

const fmt = (d: string) => new Date(d).toLocaleDateString("vi-VN");

/** Citation viewer: /documents/{id}?page=4&hl=<snippet>. The API re-checks permission. */
export function DocumentViewer() {
  const { id } = useParams<{ id: string }>();
  const params = useSearchParams();
  const router = useRouter();
  const page = Math.max(1, Number(params.get("page")) || 1);
  const hl = params.get("hl") ?? "";

  const [data, setData] = useState<PageView | null>(null);
  const [error, setError] = useState<{ status: number; message: string } | null>(null);
  const [key, setKey] = useState(`${id}/${page}`);
  if (key !== `${id}/${page}`) {
    setKey(`${id}/${page}`); // new page: show skeleton again
    setData(null);
    setError(null);
  }
  const mark = useRef<HTMLElement>(null);

  useEffect(() => {
    let cancelled = false;
    api<PageView>(`/documents/${id}/pages/${page}`)
      .then((d) => !cancelled && setData(d))
      .catch((e) => {
        if (!cancelled)
          setError(e instanceof ApiError ? { status: e.status, message: e.message }
                                         : { status: 0, message: "Không kết nối được máy chủ." });
      });
    return () => {
      cancelled = true;
    };
  }, [id, page]);

  useEffect(() => {
    mark.current?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [data]);

  function goto(p: number) {
    const q = new URLSearchParams({ page: String(p) }); // highlight only on the cited page
    if (p === Number(params.get("page") || 1) && hl) q.set("hl", hl);
    router.push(`/documents/${id}?${q}`);
  }

  return (
    <div className="mx-auto max-w-3xl space-y-4 px-4 py-6 md:px-8">
      <button
        onClick={() => router.back()}
        className="inline-flex items-center gap-1 text-sm text-muted-foreground transition-colors duration-150 hover:text-foreground focus-visible:outline-2 focus-visible:outline-ring"
      >
        <ArrowLeft className="size-4" aria-hidden /> Quay lại
      </button>

      {error ? (
        <ErrorState status={error.status} message={error.message} />
      ) : !data ? (
        <ViewerSkeleton />
      ) : (
        <div className="space-y-4 animate-in fade-in duration-200">
          <header className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <StatusChip status={FORCE[data.in_force].status}>{FORCE[data.in_force].label}</StatusChip>
              <span className="text-sm text-muted-foreground">
                {data.code} · phiên bản {data.version} · hiệu lực từ {fmt(data.effective_from)}
                {data.effective_to && ` đến ${fmt(data.effective_to)}`}
              </span>
            </div>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <h1 className="text-xl font-semibold">{data.title}</h1>
              <a
                href={`/api/documents/${data.document_id}/file`}
                target="_blank"
                rel="noopener"
                className={buttonVariants({ variant: "outline" })}
              >
                <Download aria-hidden /> File gốc
              </a>
            </div>
            {data.in_force === "expired" && (
              <p className="text-sm text-muted-foreground">
                Đây là phiên bản cũ, được giữ lại để đối chiếu với câu trả lời đã trích dẫn nó.
              </p>
            )}
          </header>

          <Card>
            <CardContent className="space-y-3 leading-relaxed">
              <PageText sections={data.sections} hl={hl} markRef={mark} />
            </CardContent>
          </Card>

          {data.page_count && data.page_count > 1 && (
            <nav className="flex items-center justify-between" aria-label="Chuyển trang">
              <Button variant="outline" disabled={page <= 1} onClick={() => goto(page - 1)}>
                <ChevronLeft aria-hidden /> Trang trước
              </Button>
              <span className="text-sm text-muted-foreground">
                Trang {data.page} / {data.page_count}
              </span>
              <Button
                variant="outline"
                disabled={page >= data.page_count}
                onClick={() => goto(page + 1)}
              >
                Trang sau <ChevronRight aria-hidden />
              </Button>
            </nav>
          )}
        </div>
      )}
    </div>
  );
}

const escape = (w: string) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Find the cited snippet in the page text, tolerant to line breaks; longest match wins. */
function findSnippet(text: string, hl: string): [number, number] | null {
  const words = hl.split(/\s+/).filter(Boolean);
  for (let n = words.length; n >= 6; n = n > 12 ? Math.floor(n / 2) : n - 2) {
    const m = new RegExp(words.slice(0, n).map(escape).join("\\s+")).exec(text);
    if (m) return [m.index, m.index + m[0].length];
  }
  return null;
}

type Block = { text: string; heading: boolean };

/** PDF text has hard line breaks mid-sentence: join them, but keep bullets, numbered
 *  items and table rows ("a | b") on their own line. The section heading becomes bold. */
function toBlocks(sections: PageView["sections"]): Block[] {
  const blocks: Block[] = [];
  const keepBreak = (line: string) => /^(\s*[•\-*]|\s*\d+(\.\d+)*\.\s)/.test(line) || line.includes(" | ");
  for (const s of sections) {
    const lines = s.text.split("\n").filter((l) => l.trim());
    if (s.section && lines[0]?.trim() === s.section.trim()) {
      blocks.push({ text: lines.shift()!.trim(), heading: true });
    }
    let cur = "";
    for (const line of lines) {
      if (cur && keepBreak(line)) {
        blocks.push({ text: cur, heading: false });
        cur = line.trim();
      } else {
        cur = cur ? `${cur} ${line.trim()}` : line.trim();
      }
    }
    if (cur) blocks.push({ text: cur, heading: false });
  }
  return blocks;
}

function PageText({
  sections,
  hl,
  markRef,
}: {
  sections: PageView["sections"];
  hl: string;
  markRef: React.RefObject<HTMLElement | null>;
}) {
  const blocks = toBlocks(sections);
  // One flat string so a snippet spanning several blocks (e.g. "4." then "4.1.") is found.
  const offsets: number[] = [];
  let flat = "";
  for (const b of blocks) {
    offsets.push(flat.length);
    flat += b.text + "\n";
  }
  const at = hl ? findSnippet(flat, hl) : null;
  const hits = (i: number) => {
    if (!at) return false;
    const from = offsets[i];
    const to = from + blocks[i].text.length;
    // a heading is marked only when fully covered: no half-highlighted "4.2. Quy tắc"
    return blocks[i].heading ? at[0] <= from && at[1] >= to : at[1] > from && at[0] < to;
  };
  const firstHit = blocks.findIndex((_, i) => hits(i)); // scroll target gets the ref

  return (
    <>
      {blocks.map((b, i) => {
        const from = offsets[i];
        const to = from + b.text.length;
        const Tag = b.heading ? "h2" : "p";
        const cls = b.heading ? "pt-2 font-semibold" : "";
        if (!at || !hits(i)) {
          return <Tag key={i} className={cls}>{b.text}</Tag>;
        }
        const a = Math.max(at[0], from) - from;
        const z = Math.min(at[1], to) - from;
        const ref = i === firstHit ? markRef : undefined;
        return (
          <Tag key={i} className={cls}>
            {b.text.slice(0, a)}
            <mark ref={ref} className="rounded bg-secondary px-0.5 text-secondary-foreground">
              {b.text.slice(a, z)}
            </mark>
            {b.text.slice(z)}
          </Tag>
        );
      })}
    </>
  );
}

function ErrorState({ status, message }: { status: number; message: string }) {
  const forbidden = status === 403;
  const Icon = forbidden ? Lock : FileX;
  return (
    <Card className="animate-in fade-in duration-200">
      <CardContent className="flex flex-col items-center gap-3 py-12 text-center">
        <Icon className="size-10 text-muted-foreground/60" aria-hidden />
        <StatusChip status="failed">{forbidden ? "Không có quyền truy cập" : "Không mở được"}</StatusChip>
        <p className="max-w-sm text-sm text-muted-foreground">
          {forbidden
            ? "Tài liệu này thuộc phạm vi bạn không được xem. Nếu cần, hãy liên hệ quản lý phòng ban phụ trách."
            : message}
        </p>
        <Link href="/chat" className={cn(buttonVariants({ variant: "outline" }), "mt-2")}>
          Về trang hỏi đáp
        </Link>
      </CardContent>
    </Card>
  );
}

function ViewerSkeleton() {
  return (
    <div className="space-y-4" aria-label="Đang tải">
      <Skeleton className="h-5 w-1/2" />
      <Skeleton className="h-7 w-3/4" />
      <Skeleton className="h-80 w-full" />
    </div>
  );
}
