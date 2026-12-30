"use client";

import { useState } from "react";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import { DEPARTMENTS, VISIBILITY_LABEL, fmtDate } from "@/components/admin/labels";
import { StatusChip } from "@/components/status-chip";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { NativeSelect } from "@/components/ui/native-select";
import { api, ApiError, type DocumentRow, type Visibility } from "@/lib/api";

const ACCEPT = ".pdf,.docx,.md,.txt";

function Field({ id, label, hint, children }: {
  id: string; label: string; hint?: string; children: React.ReactNode;
}) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>{label}</Label>
      {children}
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}

function FormError({ message }: { message: string | null }) {
  return message ? (
    <p role="alert">
      <StatusChip status="failed">{message}</StatusChip>
    </p>
  ) : null;
}

/** Shared submit logic: busy flag + friendly error from FastAPI's `detail`. */
function useSubmit() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function run(fn: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await fn();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Không kết nối được máy chủ.");
    } finally {
      setBusy(false);
    }
  }
  return { busy, error, run, setError };
}

type Props = { open: boolean; onOpenChange: (o: boolean) => void; onDone: () => void };

/** New document (new code) or, with `base`, version n+1 of base's code. */
export function UploadDialog({ base, ...p }: Props & { base?: DocumentRow | null }) {
  const { busy, error, run } = useSubmit();
  const isVersion = !!base;

  function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    if (!form.get("effective_to")) form.delete("effective_to");
    if (isVersion && !form.get("title")) form.delete("title");
    run(async () => {
      const path = isVersion ? `/admin/documents/${base!.id}/versions` : "/admin/documents";
      const doc = await api<DocumentRow>(path, { method: "POST", body: form });
      toast.success(`Đã tải lên ${doc.code} v${doc.version}`, {
        description: "Hệ thống đang xử lý, trạng thái sẽ tự cập nhật.",
      });
      p.onOpenChange(false);
      p.onDone();
    });
  }

  return (
    <Dialog open={p.open} onOpenChange={p.onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{isVersion ? `Tải phiên bản mới · ${base!.code}` : "Tải tài liệu mới"}</DialogTitle>
          <DialogDescription>
            {isVersion
              ? `Bản mới là v${base!.version + 1}, giữ phòng ban và quyền xem của bản hiện tại. Bản cũ tự hết hiệu lực vào ngày bản mới bắt đầu, sau khi bản mới xử lý xong.`
              : "Hỗ trợ PDF, DOCX, MD, TXT, tối đa 20 MB. Sau khi tải lên, tài liệu được xử lý ở nền."}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="space-y-3">
          <Field id="file" label="File">
            <Input id="file" name="file" type="file" accept={ACCEPT} required />
          </Field>
          {!isVersion && (
            <div className="grid grid-cols-2 gap-3">
              <Field id="code" label="Mã tài liệu" hint="Ví dụ HR-POL-012">
                <Input id="code" name="code" required pattern="[A-Za-z0-9][A-Za-z0-9\-]{2,39}" />
              </Field>
              <Field id="department" label="Phòng ban">
                <NativeSelect id="department" name="department" required>
                  {DEPARTMENTS.map((d) => <option key={d}>{d}</option>)}
                </NativeSelect>
              </Field>
            </div>
          )}
          <Field id="title" label={isVersion ? "Tiêu đề (để trống = giữ nguyên)" : "Tiêu đề"}>
            <Input id="title" name="title" required={!isVersion} minLength={3} maxLength={200}
                   placeholder={base?.title} />
          </Field>
          {!isVersion && (
            <Field id="visibility" label="Ai được xem">
              <NativeSelect id="visibility" name="visibility" defaultValue="department">
                {(Object.keys(VISIBILITY_LABEL) as Visibility[]).map((v) => (
                  <option key={v} value={v}>{VISIBILITY_LABEL[v]}</option>
                ))}
              </NativeSelect>
            </Field>
          )}
          <div className="grid grid-cols-2 gap-3">
            <Field id="effective_from" label="Hiệu lực từ"
                   hint={isVersion ? `Phải sau ${fmtDate(base!.effective_from)}` : undefined}>
              <Input id="effective_from" name="effective_from" type="date" required />
            </Field>
            {!isVersion && (
              <Field id="effective_to" label="Hết hiệu lực (tuỳ chọn)">
                <Input id="effective_to" name="effective_to" type="date" />
              </Field>
            )}
          </div>
          <FormError message={error} />
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => p.onOpenChange(false)}>Huỷ</Button>
            <Button type="submit" disabled={busy}>
              {busy && <Loader2 className="animate-spin" aria-hidden />}
              Tải lên
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export function EditDialog({ doc, ...p }: Props & { doc: DocumentRow | null }) {
  const { busy, error, run } = useSubmit();
  if (!doc) return null;

  function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const body = {
      title: f.get("title"),
      department: f.get("department"),
      visibility: f.get("visibility"),
      effective_from: f.get("effective_from"),
      effective_to: f.get("effective_to") || null, // empty = no end date
    };
    run(async () => {
      await api(`/admin/documents/${doc!.id}`, { method: "PATCH", body: JSON.stringify(body) });
      toast.success(`Đã cập nhật ${doc!.code} v${doc!.version}`);
      p.onOpenChange(false);
      p.onDone();
    });
  }

  return (
    <Dialog open={p.open} onOpenChange={p.onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Sửa thông tin · {doc.code} v{doc.version}</DialogTitle>
          <DialogDescription>
            Đổi phòng ban hoặc quyền xem có hiệu lực ngay ở câu hỏi tiếp theo.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="space-y-3" key={doc.id}>
          <Field id="e-title" label="Tiêu đề">
            <Input id="e-title" name="title" defaultValue={doc.title} required minLength={3} />
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field id="e-dept" label="Phòng ban">
              <NativeSelect id="e-dept" name="department" defaultValue={doc.department}>
                {DEPARTMENTS.map((d) => <option key={d}>{d}</option>)}
              </NativeSelect>
            </Field>
            <Field id="e-vis" label="Ai được xem">
              <NativeSelect id="e-vis" name="visibility" defaultValue={doc.visibility}>
                {(Object.keys(VISIBILITY_LABEL) as Visibility[]).map((v) => (
                  <option key={v} value={v}>{VISIBILITY_LABEL[v]}</option>
                ))}
              </NativeSelect>
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field id="e-from" label="Hiệu lực từ">
              <Input id="e-from" name="effective_from" type="date" defaultValue={doc.effective_from} required />
            </Field>
            <Field id="e-to" label="Hết hiệu lực" hint="Để trống = còn hiệu lực">
              <Input id="e-to" name="effective_to" type="date" defaultValue={doc.effective_to ?? ""} />
            </Field>
          </div>
          <FormError message={error} />
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => p.onOpenChange(false)}>Huỷ</Button>
            <Button type="submit" disabled={busy}>
              {busy && <Loader2 className="animate-spin" aria-hidden />}
              Lưu
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export function DeleteDialog({ doc, ...p }: Props & { doc: DocumentRow | null }) {
  const { busy, error, run } = useSubmit();
  if (!doc) return null;
  return (
    <Dialog open={p.open} onOpenChange={p.onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Xoá {doc.code} v{doc.version}?</DialogTitle>
          <DialogDescription>
            Tài liệu và {doc.chunk_count} đoạn chỉ mục sẽ bị xoá vĩnh viễn, trợ lý sẽ không trả lời
            từ tài liệu này nữa. Phiên bản cũ (nếu có) không tự mở lại hiệu lực.
          </DialogDescription>
        </DialogHeader>
        <FormError message={error} />
        <DialogFooter>
          <Button variant="outline" onClick={() => p.onOpenChange(false)}>Huỷ</Button>
          <Button
            variant="destructive"
            disabled={busy}
            onClick={() =>
              run(async () => {
                await api(`/admin/documents/${doc.id}`, { method: "DELETE" });
                toast.success(`Đã xoá ${doc.code} v${doc.version}`);
                p.onOpenChange(false);
                p.onDone();
              })
            }
          >
            {busy && <Loader2 className="animate-spin" aria-hidden />}
            Xoá
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
