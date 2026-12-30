/**
 * Tiny client for the FastAPI backend. Calls go to /api/* (same origin, rewritten by Next),
 * so the httpOnly JWT cookie is sent automatically and JS never sees the token.
 */

export type Role = "admin" | "manager" | "employee";
export type Department = "HR" | "Sales" | "IT";
export type AnswerStatus = "answered" | "not_found" | "conflict" | "error";
export type DocStatus = "pending" | "processing" | "ready" | "failed";
export type Visibility = "public" | "department" | "restricted";

export type Me = {
  id: number;
  email: string;
  full_name: string;
  department: Department;
  role: Role;
};

export type Citation = {
  n: number;
  chunk_id: number;
  document_id: number;
  code: string;
  version: number;
  title: string;
  page: number | null;
  section: string | null;
  snippet: string;
};

export type ChatResponse = {
  chat_id: number;
  message_id: number;
  status: AnswerStatus;
  answer: string;
  citations: Citation[];
  latency_ms: number;
};

export type ChatSummary = { id: number; title: string | null; created_at: string };

export type Message = {
  id: number;
  role: "user" | "assistant";
  content: string;
  citations: Citation[];
  status: AnswerStatus | null;
  created_at: string;
};

export type PageView = {
  in_force: "current" | "expired" | "future";
  document_id: number;
  code: string;
  title: string;
  version: number;
  effective_from: string;
  effective_to: string | null;
  page: number;
  page_count: number | null;
  sections: { section: string | null; text: string }[];
};

export type DocumentRow = {
  in_force: "current" | "expired" | "future";
  id: number;
  code: string;
  title: string;
  version: number;
  department: Department;
  visibility: Visibility;
  effective_from: string;
  effective_to: string | null;
  status: DocStatus;
  error_message: string | null;
  page_count: number | null;
  chunk_count: number;
};

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

/** FastAPI errors: {detail: "text"} or {detail: [{msg, loc}, ...]} for 422. */
function detailText(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return "Dữ liệu gửi lên không hợp lệ, hãy kiểm tra lại các trường.";
  if (status >= 500) return "Máy chủ đang gặp sự cố, bạn thử lại sau ít phút.";
  return "Có lỗi xảy ra, bạn thử lại nhé.";
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const isForm = init.body instanceof FormData;
  const res = await fetch(`/api${path}`, {
    ...init,
    credentials: "same-origin",
    headers: isForm ? init.headers : { "content-type": "application/json", ...init.headers },
  });
  if (res.status === 401 && !path.startsWith("/auth/login")) {
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination -- full reload resets session state
    window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
  }
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, detailText(body, res.status));
  return body as T;
}

export const post = <T>(path: string, data: unknown) =>
  api<T>(path, { method: "POST", body: JSON.stringify(data) });

export const ROLE_LABEL: Record<Role, string> = {
  admin: "Quản trị",
  manager: "Quản lý",
  employee: "Nhân viên",
};

export type UserRow = {
  id: number;
  email: string;
  full_name: string;
  department: Department;
  role: Role;
  created_at: string;
};

/** Plain-language summary of backend/app/permissions.py, for the admin users screen. */
export function accessSummary(role: Role, dept: Department): string {
  if (role === "admin") return "Mọi tài liệu của mọi phòng ban, và trang quản trị";
  if (role === "manager") return `Tài liệu toàn công ty + tài liệu phòng ${dept} (kể cả mục hạn chế)`;
  return `Tài liệu toàn công ty + tài liệu thường của phòng ${dept}`;
}

export type LibraryItem = {
  id: number;
  code: string;
  title: string;
  version: number;
  department: Department;
  visibility: Visibility;
  effective_from: string;
  effective_to: string | null;
  in_force: "current" | "expired" | "future";
  format: string;
  page_count: number | null;
};

export type Suggestions = {
  document_id: number;
  code: string;
  title: string;
  version: number;
  in_force: "current" | "expired" | "future";
  questions: string[];
};
