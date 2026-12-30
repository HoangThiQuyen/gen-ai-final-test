"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { BookOpen, Eye, MessageSquarePlus, Search } from "lucide-react";
import { toast } from "sonner";
import { FORCE_CHIP, VISIBILITY_LABEL, fmtDate } from "@/components/admin/labels";
import { useMe } from "@/components/session";
import { StatusChip } from "@/components/status-chip";
import { buttonVariants } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { accessSummary, api, ApiError, ROLE_LABEL, type LibraryItem } from "@/lib/api";
import { cn } from "@/lib/utils";

const DEPT_NAME: Record<string, string> = { HR: "Nhân sự (HR)", Sales: "Kinh doanh (Sales)", IT: "Công nghệ (IT)" };

/** "Which documents can I ask about?" The list comes pre-filtered by the API (SQL). */
export function LibraryPage() {
  const me = useMe();
  const [docs, setDocs] = useState<LibraryItem[] | null>(null);
  const [query, setQuery] = useState("");
  const [allVersions, setAllVersions] = useState(false);

  useEffect(() => {
    api<LibraryItem[]>("/documents")
      .then(setDocs)
      .catch((e) => toast.error(e instanceof ApiError ? e.message : "Không tải được thư viện"));
  }, []);

  const current = useMemo(() => (docs ?? []).filter((d) => d.in_force === "current"), [docs]);
  const groups = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = (allVersions ? docs ?? [] : current).filter(
      (d) => !q || d.title.toLowerCase().includes(q) || d.code.toLowerCase().includes(q),
    );
    // Group by WHY the user can read it: company-wide, own department, restricted (managers).
    const by = new Map<string, LibraryItem[]>();
    for (const d of list) {
      const key = d.visibility === "public" ? "0|public" : `${d.visibility === "restricted" ? 2 : 1}|${d.department}`;
      by.set(key, [...(by.get(key) ?? []), d]);
    }
    return [...by.entries()].sort(([a], [b]) => a.localeCompare(b));
  }, [docs, current, query, allVersions]);

  return (
    <div className="mx-auto max-w-6xl space-y-5 px-4 py-6 md:px-8">
      <header className="space-y-2">
        <h1 className="text-2xl font-semibold">Thư viện tài liệu</h1>
        {me && docs ? (
          <p className="max-w-3xl text-sm text-muted-foreground">
            Với vai trò <span className="font-medium text-foreground">{ROLE_LABEL[me.role]} · {me.department}</span>,
            bạn xem được <span className="font-medium text-foreground">{current.length} tài liệu đang hiệu lực</span>{" "}
            ({accessSummary(me.role, me.department).toLowerCase()}). Trợ lý chỉ trả lời từ những tài liệu này:
            câu hỏi ngoài phạm vi sẽ nhận câu &ldquo;không tìm thấy&rdquo;.
          </p>
        ) : (
          <Skeleton className="h-10 w-full max-w-3xl" />
        )}
      </header>

      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-60 flex-1">
          <Search className="pointer-events-none absolute top-2 left-2.5 size-4 text-muted-foreground" aria-hidden />
          <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Tìm theo tên hoặc mã tài liệu…"
                 aria-label="Tìm tài liệu" className="bg-card pl-8" />
        </div>
        <div role="radiogroup" aria-label="Phiên bản" className="flex rounded-lg border bg-card p-0.5 text-sm">
          {[
            { v: false, label: "Đang hiệu lực" },
            { v: true, label: "Mọi phiên bản" },
          ].map((o) => (
            <button
              key={o.label}
              role="radio"
              aria-checked={allVersions === o.v}
              onClick={() => setAllVersions(o.v)}
              className={cn(
                "rounded-md px-3 py-1 transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-ring",
                allVersions === o.v ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground",
              )}
            >
              {o.label}
            </button>
          ))}
        </div>
      </div>

      {!docs && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }, (_, i) => <Skeleton key={i} className="h-36 rounded-xl" />)}
        </div>
      )}
      {docs && groups.length === 0 && (
        <Card className="flex flex-col items-center gap-2 py-14 text-center">
          <BookOpen className="size-9 text-muted-foreground/60" aria-hidden />
          <p className="text-sm text-muted-foreground">
            {docs.length ? "Không có tài liệu nào khớp tìm kiếm." : "Bạn chưa được truy cập tài liệu nào."}
          </p>
        </Card>
      )}

      {groups.map(([dept, list]) => (
        <section key={dept} className="space-y-3 animate-in fade-in duration-200">
          <h2 className="text-sm font-semibold text-muted-foreground">
            {groupTitle(dept)} · {list.length}
          </h2>
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {list.map((d) => <DocCard key={d.id} d={d} />)}
          </ul>
        </section>
      ))}
    </div>
  );
}

/** "0|public" -> company-wide; "1|Sales" -> department; "2|HR" -> restricted (managers). */
function groupTitle(key: string) {
  const [rank, dept] = key.split("|");
  if (rank === "0") return "Tài liệu toàn công ty";
  const name = DEPT_NAME[dept] ?? dept;
  return rank === "2" ? `Phòng ${name} · hạn chế, chỉ quản lý` : `Phòng ${name}`;
}

function DocCard({ d }: { d: LibraryItem }) {
  const force = FORCE_CHIP[d.in_force];
  return (
    <li>
      <Card className={cn("flex h-full flex-col gap-3 p-4 transition-colors duration-150 hover:border-primary/40",
                          d.in_force === "expired" && "opacity-80")}>
        <div className="flex items-start justify-between gap-2">
          <p className="text-xs text-muted-foreground">
            {d.code} · v{d.version} · {d.format}{d.page_count ? ` · ${d.page_count} trang` : ""}
          </p>
          {d.in_force !== "current" && <StatusChip status={force.status}>{force.label}</StatusChip>}
        </div>
        <div className="flex-1 space-y-1">
          <h3 className="font-medium leading-snug">{d.title}</h3>
          <p className="text-xs text-muted-foreground">
            {VISIBILITY_LABEL[d.visibility]} · hiệu lực từ {fmtDate(d.effective_from)}
            {d.effective_to && ` đến ${fmtDate(d.effective_to)}`}
          </p>
        </div>
        <div className="flex gap-2">
          <Link href={`/documents/${d.id}?page=1`} className={cn(buttonVariants({ variant: "outline", size: "sm" }))}>
            <Eye aria-hidden /> Xem
          </Link>
          {d.in_force === "current" && (
            <Link href={`/chat?doc=${d.id}`}
                  className={cn(buttonVariants({ variant: "secondary", size: "sm" }))}>
              <MessageSquarePlus aria-hidden /> Hỏi về tài liệu này
            </Link>
          )}
        </div>
      </Card>
    </li>
  );
}
