"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Pencil, Search, Trash2, UserPlus, Users } from "lucide-react";
import { toast } from "sonner";
import { Forbidden } from "@/components/admin/documents-page";
import { DEPARTMENTS, fmtDate } from "@/components/admin/labels";
import { DeleteUserDialog, UserDialog } from "@/components/admin/user-dialogs";
import { useMe } from "@/components/session";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { Skeleton } from "@/components/ui/skeleton";
import { accessSummary, api, ApiError, ROLE_LABEL, type Role, type UserRow } from "@/lib/api";
import { cn } from "@/lib/utils";

type DialogState = { kind: "create" } | { kind: "edit" | "delete"; user: UserRow } | null;

export function UsersPage() {
  const me = useMe();
  const [users, setUsers] = useState<UserRow[] | null>(null);
  const [forbidden, setForbidden] = useState(false);
  const [query, setQuery] = useState("");
  const [dept, setDept] = useState("");
  const [role, setRole] = useState("");
  const [dialog, setDialog] = useState<DialogState>(null);

  const load = useCallback(async () => {
    try {
      setUsers(await api<UserRow[]>("/admin/users"));
    } catch (e) {
      if (e instanceof ApiError && e.status === 403) setForbidden(true);
      else toast.error(e instanceof ApiError ? e.message : "Không tải được danh sách người dùng");
    }
  }, []);

  useEffect(() => {
    load(); // eslint-disable-line react-hooks/set-state-in-effect -- initial fetch
  }, [load]);

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (users ?? []).filter(
      (u) =>
        (!dept || u.department === dept) &&
        (!role || u.role === role) &&
        (!q || u.full_name.toLowerCase().includes(q) || u.email.includes(q)),
    );
  }, [users, query, dept, role]);

  if (forbidden) return <Forbidden />;

  const byRole = (r: Role) => users?.filter((u) => u.role === r).length ?? 0;
  const close = (open: boolean) => !open && setDialog(null);
  const editing = dialog?.kind === "edit" ? dialog.user : null;

  return (
    <div className="mx-auto max-w-6xl space-y-5 px-4 py-6 md:px-8">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div className="space-y-1">
          <h1 className="text-2xl font-semibold">Người dùng</h1>
          {users ? (
            <p className="text-sm text-muted-foreground">
              {users.length} tài khoản · {byRole("admin")} quản trị · {byRole("manager")} quản lý ·{" "}
              {byRole("employee")} nhân viên
            </p>
          ) : (
            <Skeleton className="h-5 w-64" />
          )}
        </div>
        <Button size="lg" onClick={() => setDialog({ kind: "create" })}>
          <UserPlus aria-hidden /> Thêm nhân viên
        </Button>
      </header>

      <div className="flex flex-wrap gap-2">
        <div className="relative min-w-60 flex-1">
          <Search className="pointer-events-none absolute top-2 left-2.5 size-4 text-muted-foreground" aria-hidden />
          <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Tìm theo tên hoặc email…"
                 aria-label="Tìm người dùng" className="bg-card pl-8" />
        </div>
        <NativeSelect value={dept} onChange={(e) => setDept(e.target.value)} aria-label="Lọc phòng ban" className="w-40">
          <option value="">Mọi phòng ban</option>
          {DEPARTMENTS.map((d) => <option key={d}>{d}</option>)}
        </NativeSelect>
        <NativeSelect value={role} onChange={(e) => setRole(e.target.value)} aria-label="Lọc vai trò" className="w-36">
          <option value="">Mọi vai trò</option>
          {(Object.keys(ROLE_LABEL) as Role[]).map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}
        </NativeSelect>
      </div>

      <Card className="overflow-hidden p-0">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="border-b bg-muted/60 text-left text-xs text-muted-foreground">
              <tr>
                <th className="px-4 py-2.5 font-medium">Nhân viên</th>
                <th className="px-3 py-2.5 font-medium">Phòng ban · Vai trò</th>
                <th className="px-3 py-2.5 font-medium">Xem được</th>
                <th className="px-3 py-2.5 font-medium">Ngày tạo</th>
                <th className="px-3 py-2.5"><span className="sr-only">Thao tác</span></th>
              </tr>
            </thead>
            <tbody>
              {!users &&
                Array.from({ length: 5 }, (_, i) => (
                  <tr key={i} className="border-t">
                    <td colSpan={5} className="px-4 py-3"><Skeleton className="h-9 w-full" /></td>
                  </tr>
                ))}
              {users && shown.length === 0 && (
                <tr>
                  <td colSpan={5}>
                    <div className="flex flex-col items-center gap-2 py-14 text-center">
                      <Users className="size-9 text-muted-foreground/60" aria-hidden />
                      <p className="text-sm text-muted-foreground">Không có người dùng nào khớp bộ lọc.</p>
                    </div>
                  </td>
                </tr>
              )}
              {shown.map((u) => {
                const self = u.id === me?.id;
                return (
                  <tr key={u.id} className="border-t align-top transition-colors duration-150 hover:bg-muted/40">
                    <td className="px-4 py-3">
                      <p className="font-medium">
                        {u.full_name}
                        {self && <span className="ml-2 text-xs font-normal text-muted-foreground">(bạn)</span>}
                      </p>
                      <p className="text-xs text-muted-foreground">{u.email}</p>
                    </td>
                    <td className="px-3 py-3">
                      <p>{u.department}</p>
                      <span className={cn("mt-0.5 inline-flex rounded-full border px-2 py-0.5 text-xs",
                                          u.role === "admin" ? "border-foreground/30 font-medium" : "text-muted-foreground")}>
                        {ROLE_LABEL[u.role]}
                      </span>
                    </td>
                    <td className="max-w-72 px-3 py-3 text-xs text-muted-foreground">{accessSummary(u.role, u.department)}</td>
                    <td className="px-3 py-3 text-xs text-muted-foreground">{fmtDate(u.created_at)}</td>
                    <td className="px-3 py-2">
                      <div className="flex justify-end gap-0.5">
                        <Button variant="ghost" size="icon-sm" title="Sửa" aria-label={`Sửa ${u.full_name}`}
                                onClick={() => setDialog({ kind: "edit", user: u })}>
                          <Pencil />
                        </Button>
                        <Button variant="ghost" size="icon-sm" disabled={self}
                                title={self ? "Không thể tự xoá tài khoản của mình" : "Xoá"}
                                aria-label={`Xoá ${u.full_name}`}
                                onClick={() => setDialog({ kind: "delete", user: u })}>
                          <Trash2 />
                        </Button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>

      {/* key: remount per user so the form starts from that user's values */}
      <UserDialog key={editing?.id ?? (dialog?.kind === "create" ? "new" : "none")}
                  open={dialog?.kind === "create" || dialog?.kind === "edit"}
                  user={editing} selfId={me?.id} onOpenChange={close} onDone={load} />
      <DeleteUserDialog open={dialog?.kind === "delete"} user={dialog?.kind === "delete" ? dialog.user : null}
                        onOpenChange={close} onDone={load} />
    </div>
  );
}
