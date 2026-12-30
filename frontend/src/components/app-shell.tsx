"use client";

import { Suspense, useEffect, useSyncExternalStore } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BookOpen, FileText, LogOut, MessageSquare, PanelLeftClose, PanelLeftOpen, Users,
} from "lucide-react";
import { ChatHistory } from "@/components/chat/chat-history";
import { SessionProvider, useMe } from "@/components/session";
import { ThemeToggle } from "@/components/theme";
import { Skeleton } from "@/components/ui/skeleton";
import { api, ROLE_LABEL } from "@/lib/api";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/chat", label: "Hỏi đáp", icon: MessageSquare, adminOnly: false },
  { href: "/library", label: "Thư viện", icon: BookOpen, adminOnly: false },
  { href: "/admin/documents", label: "Quản lý tài liệu", icon: FileText, adminOnly: true },
  { href: "/admin/users", label: "Người dùng", icon: Users, adminOnly: true },
];

// ---- collapsed state: localStorage (per browser), read through useSyncExternalStore ----
const KEY = "sidebar-collapsed";
const EVENT = "sidebar-change";
function readCollapsed(): boolean {
  try {
    return localStorage.getItem(KEY) === "1";
  } catch {
    return false; // private mode / blocked storage: just start expanded
  }
}
function setCollapsed(v: boolean) {
  try {
    localStorage.setItem(KEY, v ? "1" : "0");
  } catch {}
  window.dispatchEvent(new Event(EVENT));
}
function subscribe(cb: () => void) {
  window.addEventListener(EVENT, cb);
  window.addEventListener("storage", cb); // other tabs
  return () => {
    window.removeEventListener(EVENT, cb);
    window.removeEventListener("storage", cb);
  };
}
const useCollapsed = () => useSyncExternalStore(subscribe, readCollapsed, () => false);

/** Shared layout: navy sidebar on the left, content on the right. */
export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <SessionProvider>
      <div className="flex h-screen">
        {/* usePathname suspends on dynamic routes (/documents/[id]) under cacheComponents */}
        <Suspense fallback={<aside className="w-16 shrink-0 bg-sidebar md:w-60" />}>
          <Sidebar />
        </Suspense>
        <main className="min-w-0 flex-1 overflow-y-auto">{children}</main>
      </div>
    </SessionProvider>
  );
}

const iconBtn =
  "items-center justify-center rounded-md text-sidebar-foreground/75 transition-colors duration-200 hover:bg-sidebar-accent hover:text-sidebar-foreground focus-visible:outline-2 focus-visible:outline-sidebar-ring";

function Sidebar() {
  const pathname = usePathname();
  const me = useMe();
  const collapsed = useCollapsed();
  const nav = NAV.filter((n) => !n.adminOnly || me?.role === "admin");

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "b") {
        e.preventDefault();
        setCollapsed(!readCollapsed());
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  async function logout() {
    await api("/auth/logout", { method: "POST" }).catch(() => {});
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination -- full reload resets session state
    window.location.href = "/login";
  }

  // Below md the sidebar is always the icon rail; from md up it follows `collapsed`.
  const wide = !collapsed;
  const label = wide ? "sr-only md:not-sr-only" : "sr-only"; // text: visible only when wide
  const onlyWide = wide ? "hidden md:block" : "hidden";
  const onlyRail = wide ? "md:hidden" : "";
  const toggleLabel = collapsed ? "Mở rộng thanh bên (Ctrl+B)" : "Thu gọn thanh bên (Ctrl+B)";

  return (
    <aside
      className={cn(
        "flex w-16 shrink-0 flex-col bg-sidebar text-sidebar-foreground transition-[width] duration-200 ease-out",
        wide && "md:w-60",
      )}
    >
      <div className={cn("flex items-center gap-2 py-5", wide ? "px-3 md:px-5" : "px-3")}>
        <div className={cn("min-w-0 flex-1", onlyWide)}>
          <p className="truncate text-base font-semibold leading-tight">Sao Mai</p>
          <p className="truncate text-sm text-sidebar-foreground/75">Trợ lý tri thức</p>
        </div>
        <span
          aria-hidden
          className={cn(
            "mx-auto flex size-10 items-center justify-center rounded-lg bg-sidebar-accent text-sm font-semibold",
            onlyRail,
          )}
        >
          SM
        </span>
        {wide && (
          <button onClick={() => setCollapsed(true)} aria-label={toggleLabel} aria-expanded title={toggleLabel}
                  className={cn("hidden size-8 shrink-0 md:flex", iconBtn)}>
            <PanelLeftClose className="size-4" aria-hidden />
          </button>
        )}
      </div>

      {collapsed && (
        <button onClick={() => setCollapsed(false)} aria-label={toggleLabel} aria-expanded={false}
                title={toggleLabel} className={cn("mx-auto mb-2 hidden size-9 md:flex", iconBtn)}>
          <PanelLeftOpen className="size-4" aria-hidden />
        </button>
      )}

      <nav className="flex flex-col gap-1 px-3" aria-label="Điều hướng chính">
        {nav.map(({ href, label: text, icon: Icon }) => {
          const active = pathname.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              title={text}
              aria-current={active ? "page" : undefined}
              className={cn(
                "flex h-9 items-center gap-3 rounded-md text-sm font-medium transition-colors duration-200",
                "focus-visible:outline-2 focus-visible:outline-sidebar-ring",
                wide ? "justify-center md:justify-start md:px-3" : "justify-center",
                active
                  ? "bg-sidebar-primary text-sidebar-primary-foreground"
                  : "hover:bg-sidebar-accent",
              )}
            >
              <Icon className="size-4 shrink-0" aria-hidden />
              <span className={cn("truncate", label)}>{text}</span>
            </Link>
          );
        })}
      </nav>

      {/* always flex-1 (pushes the footer down, also on mobile); history only when wide */}
      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        {pathname.startsWith("/chat") && wide && (
          <div className="hidden min-h-0 min-w-0 flex-1 flex-col md:flex">
            <ChatHistory />
          </div>
        )}
      </div>

      <div className={cn("space-y-3 border-t border-sidebar-border py-4", wide ? "px-3 md:px-5" : "px-3")}>
        <div className={onlyWide}>
          <ThemeToggle compact={false} />
        </div>
        <div className={cn("flex justify-center", onlyRail)}>
          <ThemeToggle compact />
        </div>

        {me ? (
          <div className={onlyWide}>
            <p className="truncate text-sm font-medium">{me.full_name}</p>
            <p className="text-xs text-sidebar-foreground/75">
              {ROLE_LABEL[me.role]} · {me.department}
            </p>
          </div>
        ) : (
          <Skeleton className={cn("h-9 w-full bg-sidebar-accent", onlyWide)} />
        )}
        {me && (
          <span
            title={`${me.full_name} · ${ROLE_LABEL[me.role]} · ${me.department}`}
            className={cn(
              "mx-auto flex size-9 items-center justify-center rounded-full bg-sidebar-accent text-xs font-semibold",
              onlyRail,
            )}
          >
            {initials(me.full_name)}
          </span>
        )}

        <button
          onClick={logout}
          title="Đăng xuất"
          className={cn(
            "flex items-center gap-2 rounded-md text-sm text-sidebar-foreground/75 transition-colors duration-200 hover:text-sidebar-foreground focus-visible:outline-2 focus-visible:outline-sidebar-ring",
            wide ? "mx-auto md:mx-0" : "mx-auto",
          )}
        >
          <LogOut className="size-4" aria-hidden />
          <span className={label}>Đăng xuất</span>
        </button>
      </div>
    </aside>
  );
}

/** "Trần Quốc Bảo" -> "TB": first + last word. */
function initials(name: string) {
  const w = name.trim().split(/\s+/);
  return ((w[0]?.[0] ?? "") + (w.length > 1 ? w[w.length - 1][0] : "")).toUpperCase();
}
