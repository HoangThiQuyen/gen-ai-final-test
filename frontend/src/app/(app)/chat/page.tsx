import { Suspense } from "react";
import { ChatView } from "@/components/chat/chat-view";

export const metadata = { title: "Hỏi đáp · Sao Mai" };

export default function ChatPage() {
  return (
    <Suspense>
      <ChatView />
    </Suspense>
  );
}
