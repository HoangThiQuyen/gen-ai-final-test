"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AlertTriangle, FilePlus2, FileStack, Lock, Pencil, Search, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";
import { DeleteDialog, EditDialog, UploadDialog } from "@/components/admin/document-dialogs";
import {
  DEPARTMENTS, FORCE_CHIP, STATUS_CHIP, VISIBILITY_LABEL, conflictingCodes, fmtDate,
} from "@/components/admin/labels";
import { StatusChip } from "@/components/status-chip";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { Skeleton } from "@/components/ui/skeleton";
import { api, ApiError, type DocumentRow } from "@/lib/api";
import { cn } from "@/lib/utils";

const POLL_MS = 2000;
type DialogState =
  | { kind: "upload"; base?: DocumentRow }
  | { kind: "edit" | "delete"; doc: DocumentRow }
  | null;

export function DocumentsPage() {
  const [docs, setDocs] = useState<DocumentRow[] | null>(null);
  const [forbidden, setForbidden] = useState(false);
  const [query, setQuery] = useState("");
  const [dept, setDept] = useState("");
  const [dialog, setDialog] = useState<DialogState>(null);
  const prevStatus = useRef<Map<number, string>>(new Map());

  const load = useCallback(async () => {
    try {
      const rows = await api<DocumentRow[]>("/admin/documents");
      // toast when a background ingest finishes (processing -> ready | failed)
      for (const d of rows) {
        const before = prevStatus.current.get(d.id);
        if ((before === "pending" || before === "processing") && d.status === "ready") {
          toast.success(`${d.code} v${d.version} đã sẵn sàng`, { description: `${d.chunk_count} đoạn chỉ mục` });
        } else if ((before === "pending" || before === "processing") && d.status === "failed") {
          toast.error(`${d.code} v${d.version} xử lý lỗi`, { description: d.error_message ?? undefined });
        }
      }
      prevStatus.current = new Map(rows.map((d) => [d.id, d.status]));
      setDocs(rows);
    } catch (e) {
      if (e instanceof ApiError && e.status === 403) setForbidden(true);
      else toast.error(e instanceof ApiError ? e.message : "Không tải được danh sách tài liệu");
    }
  }, []);

  useEffect(() => {
    load(); // eslint-disable-line react-hooks/set-state-in-effect -- initial fetch
  }, [load]);

  // Poll only while something is still being ingested.
  const busy = docs?.some((d) => d.status === "pending" || d.status === "processing");
  useEffect(() => {
    if (!busy) return;
    const t = setInterval(load, POLL_MS);
    return () => clearInterval(t);
  }, [busy, load]);

  const conflicts = useMemo(() => conflictingCodes(docs ?? []), [docs]);
  const groups = useMemo(() => {
    const q = query.trim().toLowerCase();
    const shown = (docs ?? []).filter(
      (d) =>
        (!dept || d.department === dept) &&
        (!q || d.code.toLowerCase().includes(q) || d.title.toLowerCase().includes(q)),
    );
    const byCode = new Map<string, DocumentRow[]>();
    for (const d of shown) byCode.set(d.code, [...(byCode.get(d.code) ?? []), d]);
    for (const list of byCode.values()) list.sort((a, b) => b.version - a.version); // newest first
    return [...byCode.entries()];
  }, [docs, query, dept]);

  if (forbidden) return <Forbidden />;

  const count = (s: string) => docs?.filter((d) => d.status === s).length ?? 0;
  const close = (open: boolean) => !open && setDialog(null);

  return (
    <div className="mx-auto max-w-6xl space-y-5 px-4 py-6 md:px-8">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div className="space-y-1">
          <h1 className="text-2xl font-semibold">Quản lý tài liệu</h1>
          <div className="flex flex-wrap gap-2 text-sm">
            {docs ? (
              <>
                <StatusChip status="ready">{count("ready")} sẵn sàng</StatusChip>
                {count("pending") + count("processing") > 0 && (
                  <StatusChip status="processing">
                    {count("pending") + count("processing")} đang xử lý
                  </StatusChip>
                )}
                {count("failed") > 0 && <StatusChip status="failed">{count("failed")} lỗi</StatusChip>}
                {conflicts.size > 0 && (
                  <StatusChip status="processing">{conflicts.size} mã có phiên bản mâu thuẫn</StatusChip>
                )}
              </>
            ) : (
              <Skeleton className="h-5 w-48" />
            )}
          </div>
        </div>
        <Button size="lg" onClick={() => setDialog({ kind: "upload" })}>
          <Upload aria-hidden /> Tải tài liệu mới
        </Button>
      </header>

      <div className="flex flex-wrap gap-2">
        <div className="relative min-w-60 flex-1">
          <Search className="pointer-events-none absolute top-2 left-2.5 size-4 text-muted-foreground" aria-hidden />
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Tìm theo mã hoặc tiêu đề…"
            aria-label="Tìm tài liệu"
            className="bg-card pl-8"
          />
        </div>
        <NativeSelect value={dept} onChange={(e) => setDept(e.target.value)} aria-label="Lọc phòng ban" className="w-40">
          <option value="">Mọi phòng ban</option>
          {DEPARTMENTS.map((d) => <option key={d}>{d}</option>)}
        </NativeSelect>
      </div>

      <Card className="overflow-hidden p-0">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="border-b bg-muted/60 text-left text-xs text-muted-foreground">
              <tr>
                <th className="px-4 py-2.5 font-medium">Tài liệu</th>
                <th className="px-3 py-2.5 font-medium">Phòng ban · Quyền xem</th>
                <th className="px-3 py-2.5 font-medium">Hiệu lực</th>
                <th className="px-3 py-2.5 font-medium">Trạng thái</th>
                <th className="px-3 py-2.5 text-right font-medium">Đoạn</th>
                <th className="px-3 py-2.5"><span className="sr-only">Thao tác</span></th>
              </tr>
            </thead>
            <tbody>
              {!docs && <SkeletonRows />}
              {docs && groups.length === 0 && (
                <tr>
                  <td colSpan={6}><Empty filtered={docs.length > 0} onUpload={() => setDialog({ kind: "upload" })} /></td>
                </tr>
              )}
              {groups.map(([code, versions]) =>
                versions.map((d, i) => (
                  <Row
                    key={d.id}
                    d={d}
                    first={i === 0}
                    conflict={conflicts.has(code) && d.in_force === "current" && d.status === "ready"}
                    onVersion={() => setDialog({ kind: "upload", base: d })}
                    onEdit={() => setDialog({ kind: "edit", doc: d })}
                    onDelete={() => setDialog({ kind: "delete", doc: d })}
                  />
                )),
              )}
            </tbody>
          </table>
        </div>
      </Card>

      <UploadDialog
        open={dialog?.kind === "upload"}
        base={dialog?.kind === "upload" ? dialog.base : null}
        onOpenChange={close}
        onDone={load}
      />
      <EditDialog open={dialog?.kind === "edit"} doc={dialog?.kind === "edit" ? dialog.doc : null}
                  onOpenChange={close} onDone={load} />
      <DeleteDialog open={dialog?.kind === "delete"} doc={dialog?.kind === "delete" ? dialog.doc : null}
                    onOpenChange={close} onDone={load} />
    </div>
  );
}

function Row({ d, first, conflict, onVersion, onEdit, onDelete }: {
  d: DocumentRow; first: boolean; conflict: boolean;
  onVersion: () => void; onEdit: () => void; onDelete: () => void;
}) {
  const st = STATUS_CHIP[d.status];
  const force = FORCE_CHIP[d.in_force];
  const working = d.status === "pending" || d.status === "processing";
  return (
    <tr className={cn("align-top transition-colors duration-150 hover:bg-muted/40", first ? "border-t" : "", d.in_force === "expired" && "text-muted-foreground")}>
      <td className={cn("px-4 py-3", !first && "pl-9")}>
        <div className="flex items-center gap-2">
          {!first && <FileStack className="size-3.5 shrink-0 text-muted-foreground" aria-label="Phiên bản cũ hơn" />}
          <span className="font-medium text-foreground">{d.code}</span>
          <span className="text-xs text-muted-foreground">v{d.version}</span>
        </div>
        <p className="mt-0.5 max-w-xs truncate" title={d.title}>{d.title}</p>
      </td>
      <td className="px-3 py-3">
        <p>{d.department}</p>
        <p className="text-xs text-muted-foreground">{VISIBILITY_LABEL[d.visibility]}</p>
      </td>
      <td className="px-3 py-3">
        <div className="flex flex-wrap items-center gap-1.5">
          <StatusChip status={force.status}>{force.label}</StatusChip>
          {conflict && (
            <StatusChip status="processing">
              <AlertTriangle className="mr-1 size-3" aria-hidden /> Mâu thuẫn
            </StatusChip>
          )}
        </div>
        <p className="mt-1 text-xs text-muted-foreground">
          {fmtDate(d.effective_from)} → {d.effective_to ? fmtDate(d.effective_to) : "không thời hạn"}
        </p>
      </td>
      <td className="px-3 py-3">
        <StatusChip status={st.status}>
          {working && <span className="mr-1.5 size-1.5 animate-pulse rounded-full bg-current" aria-hidden />}
          {st.label}
        </StatusChip>
        {d.status === "failed" && d.error_message && (
          <p className="mt-1 max-w-56 text-xs text-failed">{d.error_message}</p>
        )}
      </td>
      <td className="px-3 py-3 text-right tabular-nums">{d.status === "ready" ? d.chunk_count : "–"}</td>
      <td className="px-3 py-2">
        <div className="flex justify-end gap-0.5">
          {first && (
            <Button variant="ghost" size="icon-sm" onClick={onVersion} disabled={working}
                    aria-label={`Tải phiên bản mới cho ${d.code}`} title="Tải phiên bản mới">
              <FilePlus2 />
            </Button>
          )}
          <Button variant="ghost" size="icon-sm" onClick={onEdit} aria-label={`Sửa ${d.code} v${d.version}`} title="Sửa thông tin">
            <Pencil />
          </Button>
          <Button variant="ghost" size="icon-sm" onClick={onDelete} disabled={working}
                  aria-label={`Xoá ${d.code} v${d.version}`} title="Xoá">
            <Trash2 />
          </Button>
        </div>
      </td>
    </tr>
  );
}

function SkeletonRows() {
  return Array.from({ length: 6 }, (_, i) => (
    <tr key={i} className="border-t">
      <td className="px-4 py-3" colSpan={6}><Skeleton className="h-9 w-full" /></td>
    </tr>
  ));
}

function Empty({ filtered, onUpload }: { filtered: boolean; onUpload: () => void }) {
  return (
    <div className="flex flex-col items-center gap-3 py-14 text-center">
      <FileStack className="size-9 text-muted-foreground/60" aria-hidden />
      {filtered ? (
        <p className="text-sm text-muted-foreground">Không có tài liệu nào khớp bộ lọc.</p>
      ) : (
        <>
          <p className="text-sm text-muted-foreground">
            Chưa có tài liệu nào. Tải tài liệu đầu tiên, hoặc chạy <code>data/seed.py</code> để nạp bộ mẫu.
          </p>
          <Button onClick={onUpload}><Upload aria-hidden /> Tải tài liệu mới</Button>
        </>
      )}
    </div>
  );
}

export function Forbidden() {
  return (
    <div className="mx-auto max-w-xl px-4 py-16">
      <Card className="flex flex-col items-center gap-3 py-12 text-center">
        <Lock className="size-10 text-muted-foreground/60" aria-hidden />
        <StatusChip status="failed">Không có quyền truy cập</StatusChip>
        <p className="max-w-sm text-sm text-muted-foreground">Trang này chỉ dành cho quản trị viên.</p>
      </Card>
    </div>
  );
}
