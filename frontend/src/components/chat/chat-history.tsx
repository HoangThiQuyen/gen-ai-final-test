"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Plus } from "lucide-react";
import { CHATS_CHANGED } from "@/components/chat/chat-view";
import { api, type ChatSummary } from "@/lib/api";
import { cn } from "@/lib/utils";

/** The caller's own chats (GET /chats), in the navy sidebar. */
export function ChatHistory() {
  const params = useSearchParams();
  const activeId = Number(params.get("id")) || null;
  const [chats, setChats] = useState<ChatSummary[] | null>(null);

  useEffect(() => {
    const load = () => api<ChatSummary[]>("/chats").then(setChats).catch(() => setChats([]));
    load();
    window.addEventListener(CHATS_CHANGED, load);
    return () => window.removeEventListener(CHATS_CHANGED, load);
  }, []);

  return (
    <div className="mt-5 flex min-h-0 min-w-0 flex-1 flex-col px-3">
      <div className="flex items-center justify-between px-3 pb-2">
        <p className="text-xs font-medium uppercase tracking-wide text-sidebar-foreground/60">
          Gần đây
        </p>
        <Link
          href="/chat"
          aria-label="Cuộc trò chuyện mới"
          className="rounded-md p-1 text-sidebar-foreground/75 transition-colors duration-200 hover:bg-sidebar-accent hover:text-sidebar-foreground focus-visible:outline-2 focus-visible:outline-sidebar-ring"
        >
          <Plus className="size-4" aria-hidden />
        </Link>
      </div>
      <ul className="min-h-0 flex-1 space-y-0.5 overflow-y-auto">
        {chats?.length === 0 && (
          <li className="px-3 text-xs text-sidebar-foreground/60">Chưa có cuộc trò chuyện nào</li>
        )}
        {chats?.map((c) => (
          <li key={c.id}>
            <Link
              href={`/chat?id=${c.id}`}
              title={c.title ?? undefined}
              className={cn(
                "block truncate rounded-md px-3 py-1.5 text-sm transition-colors duration-200",
                "focus-visible:outline-2 focus-visible:outline-sidebar-ring",
                c.id === activeId
                  ? "bg-sidebar-accent text-sidebar-foreground"
                  : "text-sidebar-foreground/80 hover:bg-sidebar-accent hover:text-sidebar-foreground",
              )}
            >
              {c.title ?? "Cuộc trò chuyện"}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
