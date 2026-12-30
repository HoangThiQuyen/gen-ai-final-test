"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { StatusChip } from "@/components/status-chip";
import { ApiError, post } from "@/lib/api";

// Demo accounts from data/COMPANY.md (shared password, see README).
const DEMO = [
  { email: "admin@saomai.vn", who: "Trần Quốc Bảo", role: "Quản trị · IT" },
  { email: "thu.hr@saomai.vn", who: "Phạm Minh Thu", role: "Quản lý · HR" },
  { email: "lan.hr@saomai.vn", who: "Nguyễn Thị Lan", role: "Nhân viên · HR" },
  { email: "hung.sales@saomai.vn", who: "Lê Văn Hùng", role: "Quản lý · Sales" },
  { email: "minh.sales@saomai.vn", who: "Trần Đức Minh", role: "Nhân viên · Sales" },
  { email: "khoa.it@saomai.vn", who: "Võ Đăng Khoa", role: "Nhân viên · IT" },
];

export function LoginForm() {
  const params = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await post("/auth/login", { email, password });
      const next = params.get("next");
      // only same-site paths: never redirect to another origin
      window.location.href = next?.startsWith("/") && !next.startsWith("//") ? next : "/chat";
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Không kết nối được máy chủ.");
      setBusy(false);
    }
  }

  return (
    <Card className="animate-in fade-in duration-200">
      <CardContent className="space-y-5">
        <form onSubmit={submit} className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="ten@saomai.vn"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="password">Mật khẩu</Label>
            <Input
              id="password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          {error && (
            <p role="alert">
              <StatusChip status="failed">{error}</StatusChip>
            </p>
          )}
          <Button type="submit" className="h-9 w-full" disabled={busy}>
            {busy && <Loader2 className="animate-spin" aria-hidden />}
            Đăng nhập
          </Button>
        </form>

        <div className="space-y-2 border-t pt-4">
          <p className="text-xs text-muted-foreground">
            Tài khoản demo (mật khẩu chung trong README). Bấm để điền email:
          </p>
          <ul className="grid grid-cols-2 gap-2">
            {DEMO.map((d) => (
              <li key={d.email}>
                <button
                  type="button"
                  onClick={() => setEmail(d.email)}
                  className="w-full rounded-md border bg-card px-2.5 py-1.5 text-left transition-colors duration-150 hover:bg-muted focus-visible:outline-2 focus-visible:outline-ring"
                >
                  <span className="block truncate text-sm font-medium">{d.who}</span>
                  <span className="block text-xs text-muted-foreground">{d.role}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </CardContent>
    </Card>
  );
}
