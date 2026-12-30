"use client";

import { useState } from "react";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import { DEPARTMENTS } from "@/components/admin/labels";
import { StatusChip } from "@/components/status-chip";
import { Button } from "@/components/ui/button";
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { NativeSelect } from "@/components/ui/native-select";
import {
  accessSummary, api, ApiError, ROLE_LABEL, type Department, type Role, type UserRow,
} from "@/lib/api";

const ROLES: Role[] = ["employee", "manager", "admin"];
type Props = { open: boolean; onOpenChange: (o: boolean) => void; onDone: () => void };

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
  return { busy, error, run };
}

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

/** Create (user = null) or edit. Role/department show a live "will be able to read" line. */
export function UserDialog({ user, selfId, ...p }: Props & { user: UserRow | null; selfId?: number }) {
  const { busy, error, run } = useSubmit();
  const isEdit = !!user;
  const isSelf = user?.id === selfId;
  const [role, setRole] = useState<Role>(user?.role ?? "employee");
  const [dept, setDept] = useState<Department>(user?.department ?? "HR");

  function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const password = String(f.get("password") ?? "");
    const body: Record<string, unknown> = {
      full_name: f.get("full_name"),
      department: dept,
      ...(isSelf ? {} : { role }), // never send own role: the API refuses self-demotion
    };
    if (!isEdit) body.email = f.get("email");
    if (password) body.password = password;
    run(async () => {
      const saved = await api<UserRow>(isEdit ? `/admin/users/${user!.id}` : "/admin/users", {
        method: isEdit ? "PATCH" : "POST",
        body: JSON.stringify(body),
      });
      toast.success(isEdit ? `Đã cập nhật ${saved.full_name}` : `Đã thêm ${saved.full_name}`, {
        description: isEdit ? "Thay đổi áp dụng ngay ở lần thao tác tiếp theo của người này." : saved.email,
      });
      p.onOpenChange(false);
      p.onDone();
    });
  }

  return (
    <Dialog open={p.open} onOpenChange={p.onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{isEdit ? `Sửa · ${user!.full_name}` : "Thêm nhân viên"}</DialogTitle>
          <DialogDescription>
            {isEdit ? user!.email : "Nhân viên đăng nhập bằng email và mật khẩu bạn đặt ở đây."}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="space-y-3">
          <Field id="u-name" label="Họ tên">
            <Input id="u-name" name="full_name" defaultValue={user?.full_name} required minLength={2} />
          </Field>
          {!isEdit && (
            <Field id="u-email" label="Email">
              <Input id="u-email" name="email" type="email" required placeholder="ten@saomai.vn" />
            </Field>
          )}
          <div className="grid grid-cols-2 gap-3">
            <Field id="u-dept" label="Phòng ban">
              <NativeSelect id="u-dept" value={dept} onChange={(e) => setDept(e.target.value as Department)}>
                {DEPARTMENTS.map((d) => <option key={d}>{d}</option>)}
              </NativeSelect>
            </Field>
            <Field id="u-role" label="Vai trò" hint={isSelf ? "Không tự đổi vai trò của mình" : undefined}>
              <NativeSelect id="u-role" value={role} disabled={isSelf}
                            onChange={(e) => setRole(e.target.value as Role)}>
                {ROLES.map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}
              </NativeSelect>
            </Field>
          </div>
          <p className="rounded-md bg-muted px-3 py-2 text-xs text-muted-foreground">
            <span className="font-medium text-foreground">Xem được: </span>
            {accessSummary(role, dept)}
          </p>
          <Field id="u-pass" label={isEdit ? "Mật khẩu mới (để trống = giữ nguyên)" : "Mật khẩu"}
                 hint="Tối thiểu 6 ký tự">
            <Input id="u-pass" name="password" type="password" autoComplete="new-password"
                   required={!isEdit} minLength={6} />
          </Field>
          {error && <p role="alert"><StatusChip status="failed">{error}</StatusChip></p>}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => p.onOpenChange(false)}>Huỷ</Button>
            <Button type="submit" disabled={busy}>
              {busy && <Loader2 className="animate-spin" aria-hidden />}
              {isEdit ? "Lưu" : "Thêm"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export function DeleteUserDialog({ user, ...p }: Props & { user: UserRow | null }) {
  const { busy, error, run } = useSubmit();
  if (!user) return null;
  return (
    <Dialog open={p.open} onOpenChange={p.onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Xoá {user.full_name}?</DialogTitle>
          <DialogDescription>
            Tài khoản {user.email} và toàn bộ lịch sử hỏi đáp của người này sẽ bị xoá; người này
            bị đăng xuất ngay. Tài liệu họ đã tải lên vẫn được giữ.
          </DialogDescription>
        </DialogHeader>
        {error && <p role="alert"><StatusChip status="failed">{error}</StatusChip></p>}
        <DialogFooter>
          <Button variant="outline" onClick={() => p.onOpenChange(false)}>Huỷ</Button>
          <Button
            variant="destructive"
            disabled={busy}
            onClick={() =>
              run(async () => {
                await api(`/admin/users/${user.id}`, { method: "DELETE" });
                toast.success(`Đã xoá ${user.full_name}`);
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
