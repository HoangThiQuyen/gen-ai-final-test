import type { Department, DocStatus, DocumentRow, Visibility } from "@/lib/api";

export const DEPARTMENTS: Department[] = ["HR", "Sales", "IT"];

export const VISIBILITY_LABEL: Record<Visibility, string> = {
  public: "Toàn công ty",
  department: "Trong phòng ban",
  restricted: "Hạn chế (quản lý)",
};

export const STATUS_CHIP: Record<DocStatus, { status: "ready" | "processing" | "failed"; label: string }> = {
  pending: { status: "processing", label: "Chờ xử lý" },
  processing: { status: "processing", label: "Đang xử lý" },
  ready: { status: "ready", label: "Sẵn sàng" },
  failed: { status: "failed", label: "Lỗi" },
};

export const FORCE_CHIP: Record<DocumentRow["in_force"], { status: "ready" | "processing" | "failed"; label: string }> = {
  current: { status: "ready", label: "Đang hiệu lực" },
  expired: { status: "failed", label: "Hết hiệu lực" },
  future: { status: "processing", label: "Sắp hiệu lực" },
};

export const fmtDate = (d: string) => new Date(d).toLocaleDateString("vi-VN");

/** Codes with 2+ ready versions in force at the same time: the chat answers "conflict". */
export function conflictingCodes(docs: DocumentRow[]): Set<string> {
  const count = new Map<string, number>();
  for (const d of docs) {
    if (d.status === "ready" && d.in_force === "current") {
      count.set(d.code, (count.get(d.code) ?? 0) + 1);
    }
  }
  return new Set([...count].filter(([, n]) => n > 1).map(([c]) => c));
}
