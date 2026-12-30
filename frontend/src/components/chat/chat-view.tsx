"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { AlertTriangle, BookOpen, Eye, SearchX, SendHorizontal } from "lucide-react";
import { toast } from "sonner";
import { AnswerText } from "@/components/chat/answer-text";
import { SourceCard, SourcesPanel } from "@/components/chat/sources-panel";
import { useMe } from "@/components/session";
import { StatusChip } from "@/components/status-chip";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  api, ApiError, post, type ChatResponse, type Department, type Message, type Suggestions,
} from "@/lib/api";
import { cn } from "@/lib/utils";

const MAX = 1000;
export const CHATS_CHANGED = "chats:changed"; // sidebar history listens to this

const EXAMPLES: Record<Department | "all", string[]> = {
  all: ["Lịch nghỉ Tết Nguyên đán 2026 kéo dài mấy ngày?"],
  HR: ["Nhân viên chính thức được nghỉ phép năm bao nhiêu ngày?",
       "Làm thêm giờ vào ngày lễ được trả bao nhiêu phần trăm lương?"],
  Sales: ["Giá gói Pro hiện tại là bao nhiêu?",
          "Khách trả trước 12 tháng được giảm bao nhiêu?"],
  IT: ["Sự cố mức nghiêm trọng cao phải phản hồi trong bao lâu?",
       "Cách kết nối VPN khi làm việc từ xa?"],
};

export function ChatView() {
  const router = useRouter();
  const params = useSearchParams();
  const me = useMe();
  const urlId = params.get("id") ? Number(params.get("id")) : null;

  const [chatId, setChatId] = useState<number | null>(urlId);
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  // ?doc=ID from the library ("Hỏi về tài liệu này"): ONLY changes the suggested questions.
  // The question itself still searches every document the user may read.
  const docId = params.get("doc") ? Number(params.get("doc")) : null;
  const [loaded, setLoaded] = useState<Suggestions | null>(null);
  const scope = loaded && loaded.document_id === docId ? loaded : null;
  const [pending, setPending] = useState(false);
  const [selected, setSelected] = useState<{ msg: number | null; n: number | null }>({
    msg: null,
    n: null,
  });
  const bottom = useRef<HTMLDivElement>(null);

  // URL changed (sidebar click / "new chat"): reset during render, React's recommended way.
  // When WE just created the chat, urlId === chatId already, so nothing is reset.
  const [prevUrlId, setPrevUrlId] = useState(urlId);
  if (urlId !== prevUrlId) {
    setPrevUrlId(urlId);
    if (urlId !== chatId) {
      setChatId(urlId);
      setMessages([]);
      setSelected({ msg: null, n: null });
    }
  }
  const loadingHistory = chatId !== null && messages.length === 0 && !pending;

  // Fetch an existing chat's messages (only when we have none for it yet).
  useEffect(() => {
    if (chatId === null || messages.length > 0) return;
    let cancelled = false; // user clicked another chat before this one loaded
    api<Message[]>(`/chats/${chatId}`)
      .then((m) => !cancelled && setMessages(m))
      .catch((e) => {
        if (cancelled) return;
        toast.error(e instanceof ApiError ? e.message : "Không tải được cuộc trò chuyện");
        router.replace("/chat");
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chatId]);

  useEffect(() => {
    if (docId === null) return;
    let cancelled = false;
    api<Suggestions>(`/documents/${docId}/suggestions`)
      .then((s) => !cancelled && setLoaded(s))
      .catch((e) => {
        if (cancelled) return;
        toast.error(e instanceof ApiError ? e.message : "Không mở được tài liệu");
        router.replace(chatId ? `/chat?id=${chatId}` : "/chat"); // drop the scope
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [docId]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, pending]);

  const assistant = messages.filter((m) => m.role === "assistant");
  const shownMsg =
    messages.find((m) => m.id === selected.msg) ?? assistant[assistant.length - 1] ?? null;

  async function send(text: string) {
    const q = text.trim();
    if (!q || pending || q.length > MAX) return;
    const temp: Message = {
      id: -Date.now(), role: "user", content: q, citations: [], status: null,
      created_at: new Date().toISOString(),
    };
    setMessages((m) => [...m, temp]);
    setQuestion("");
    setPending(true);
    try {
      const r = await post<ChatResponse>("/chat", { question: q, chat_id: chatId });
      const reply: Message = {
        id: r.message_id, role: "assistant", content: r.answer, citations: r.citations,
        status: r.status, created_at: new Date().toISOString(),
      };
      setMessages((m) => [...m, reply]);
      setSelected({ msg: r.message_id, n: null });
      if (chatId === null) {
        setChatId(r.chat_id);
        router.replace(`/chat?id=${r.chat_id}`);
        window.dispatchEvent(new Event(CHATS_CHANGED));
      }
    } catch (e) {
      setMessages((m) => m.filter((x) => x.id !== temp.id));
      setQuestion(q); // give the question back so nothing is lost
      toast.error(e instanceof ApiError ? e.message : "Không gửi được câu hỏi, bạn thử lại nhé.");
    } finally {
      setPending(false);
    }
  }

  function cite(msgId: number, n: number) {
    setSelected({ msg: msgId, n });
  }

  return (
    <div className="flex h-full">
      <section className="flex min-w-0 flex-1 flex-col">
        <div className="flex-1 overflow-y-auto px-4 py-6 md:px-8">
          <div className="mx-auto max-w-3xl space-y-5">
            {loadingHistory && <HistorySkeleton />}
            {!loadingHistory && messages.length === 0 && !pending && (
              <EmptyState
                scope={scope}
                scoped={docId !== null}
                examples={[...(me ? EXAMPLES[me.department] : []), ...EXAMPLES.all]}
                onPick={send}
              />
            )}
            {messages.map((m) =>
              m.role === "user" ? (
                <UserBubble key={m.id} text={m.content} />
              ) : (
                <AssistantMessage
                  key={m.id}
                  m={m}
                  activeN={shownMsg?.id === m.id ? selected.n : null}
                  onCite={(n) => cite(m.id, n)}
                />
              ),
            )}
            {pending && <TypingDots />}
            <div ref={bottom} />
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(question);
          }}
          className="border-t bg-card px-4 py-3 md:px-8"
        >
          <div className="mx-auto flex max-w-3xl items-end gap-2">
            <div className="relative flex-1">
              <Textarea
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                    e.preventDefault();
                    send(question);
                  }
                }}
                rows={2}
                placeholder="Đặt câu hỏi về tài liệu nội bộ… (Enter để gửi, Shift+Enter xuống dòng)"
                autoFocus={docId !== null}
                aria-label="Câu hỏi"
                className="max-h-40 resize-none pr-16"
                disabled={pending}
              />
              <span
                className={cn(
                  "pointer-events-none absolute right-3 bottom-2 text-xs",
                  question.length > MAX ? "text-failed" : "text-muted-foreground",
                )}
              >
                {question.length}/{MAX}
              </span>
            </div>
            <Button
              type="submit"
              size="icon-lg"
              disabled={pending || !question.trim() || question.length > MAX}
              aria-label="Gửi câu hỏi"
            >
              <SendHorizontal />
            </Button>
          </div>
        </form>
      </section>

      <SourcesPanel
        key={shownMsg?.id ?? "none"}
        citations={shownMsg?.citations ?? []}
        activeN={selected.n}
        onSelect={(n) => shownMsg && cite(shownMsg.id, n)}
      />
    </div>
  );
}

function UserBubble({ text }: { text: string }) {
  return (
    <div className="flex justify-end animate-in fade-in slide-in-from-bottom-1 duration-200">
      <p className="max-w-[80%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-secondary px-4 py-2.5 font-medium text-secondary-foreground">
        {text}
      </p>
    </div>
  );
}

function AssistantMessage({
  m,
  activeN,
  onCite,
}: {
  m: Message;
  activeN: number | null;
  onCite: (n: number) => void;
}) {
  const muted = m.status === "not_found" || m.status === "error";
  return (
    <div className="flex animate-in fade-in slide-in-from-bottom-1 duration-200">
      <div
        className={cn(
          "max-w-[90%] space-y-3 rounded-2xl rounded-bl-sm border bg-card px-4 py-3",
          muted && "text-muted-foreground",
        )}
      >
        {m.status === "conflict" && (
          <StatusChip status="processing">
            <AlertTriangle className="mr-1 size-3" aria-hidden />
            Các phiên bản tài liệu đang mâu thuẫn
          </StatusChip>
        )}
        {m.status === "error" && <StatusChip status="failed">Hệ thống đang gặp sự cố</StatusChip>}
        {m.status === "not_found" ? (
          <div className="flex gap-2">
            <SearchX className="mt-0.5 size-4 shrink-0" aria-hidden />
            <p className="leading-relaxed">{m.content}</p>
          </div>
        ) : (
          <AnswerText text={m.content} activeN={activeN} onCite={onCite} />
        )}
        {/* below xl the right panel is hidden: show sources inline */}
        {m.citations.length > 0 && (
          <ul className="space-y-2 xl:hidden">
            {m.citations.map((c) => (
              <li key={c.n}>
                <SourceCard c={c} active={activeN === c.n} onSelect={onCite} />
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

function TypingDots() {
  return (
    <div className="flex animate-in fade-in duration-200" role="status" aria-label="Đang trả lời">
      <div className="flex items-center gap-1 rounded-2xl rounded-bl-sm border bg-card px-4 py-3.5">
        {[0, 150, 300].map((d) => (
          <span
            key={d}
            className="size-2 animate-bounce rounded-full bg-muted-foreground/60"
            style={{ animationDelay: `${d}ms` }}
          />
        ))}
        <span className="ml-2 text-xs text-muted-foreground">Đang tìm trong tài liệu…</span>
      </div>
    </div>
  );
}

function HistorySkeleton() {
  return (
    <div className="space-y-5" aria-label="Đang tải">
      <Skeleton className="ml-auto h-10 w-2/3 rounded-2xl" />
      <Skeleton className="h-24 w-4/5 rounded-2xl" />
    </div>
  );
}

function EmptyState({ scope, scoped, examples, onPick }: {
  scope: Suggestions | null; scoped: boolean; examples: string[]; onPick: (q: string) => void;
}) {
  if (scoped && !scope) {
    return (
      <div className="flex flex-col items-center gap-3 py-16" aria-label="Đang tải">
        <Skeleton className="h-7 w-72" />
        <Skeleton className="h-4 w-96" />
        <Skeleton className="h-8 w-80 rounded-full" />
      </div>
    );
  }
  const items = scope ? scope.questions : examples;
  return (
    <div className="flex flex-col items-center gap-5 py-16 text-center animate-in fade-in duration-200">
      <div className="space-y-1">
        <h1 className="text-xl font-semibold">
          {scope ? <>Gợi ý câu hỏi về &ldquo;{scope.title}&rdquo;</> : "Bạn muốn hỏi gì hôm nay?"}
        </h1>
        <p className="max-w-md text-sm text-muted-foreground">
          {scope
            ? `Các câu dưới đây lấy từ chính ${scope.code}. Bạn vẫn có thể hỏi về bất kỳ tài liệu nào mình được xem; mỗi ý trả lời đều kèm nguồn.`
            : "Trợ lý chỉ trả lời từ những tài liệu bạn được phép xem, mỗi ý đều kèm nguồn. Không tìm thấy thì trợ lý sẽ nói rõ, không đoán."}
        </p>
      </div>
      {items.length > 0 && (
        <div className="flex max-w-xl flex-wrap justify-center gap-2">
          {items.map((q) => (
            <button
              key={q}
              onClick={() => onPick(q)}
              className="rounded-full border bg-card px-3.5 py-1.5 text-sm transition-colors duration-150 hover:border-primary/50 hover:bg-muted focus-visible:outline-2 focus-visible:outline-ring"
            >
              {q}
            </button>
          ))}
        </div>
      )}
      {scope && (
        <Link
          href={`/documents/${scope.document_id}?page=1`}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-ring"
        >
          <Eye className="size-4" aria-hidden /> Mở tài liệu {scope.code}
        </Link>
      )}
      {!scope && (
        <Link
          href="/library"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-ring"
        >
          <BookOpen className="size-4" aria-hidden /> Xem các tài liệu bạn được truy cập
        </Link>
      )}
    </div>
  );
}
