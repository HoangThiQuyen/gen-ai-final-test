import { Suspense } from "react";
import { LoginForm } from "./login-form";

export const metadata = { title: "Đăng nhập · Sao Mai" };

export default function LoginPage() {
  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-10">
      <div className="w-full max-w-md space-y-6">
        <div className="space-y-1 text-center">
          <h1 className="text-2xl font-semibold">Trợ lý tri thức Sao Mai</h1>
          <p className="text-sm text-muted-foreground">
            Hỏi đáp tài liệu nội bộ, có trích dẫn nguồn và phân quyền theo phòng ban.
          </p>
        </div>
        <Suspense>
          <LoginForm />
        </Suspense>
      </div>
    </div>
  );
}
