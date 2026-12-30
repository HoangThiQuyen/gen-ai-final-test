import { Suspense } from "react";
import { DocumentViewer } from "@/components/document-viewer";

export const metadata = { title: "Xem tài liệu · Sao Mai" };

export default function DocumentPage() {
  return (
    <Suspense>
      <DocumentViewer />
    </Suspense>
  );
}
