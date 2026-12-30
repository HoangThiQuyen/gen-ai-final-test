"use client";

import { useSyncExternalStore } from "react";
import { ThemeProvider as NextThemes, useTheme } from "next-themes";
import { Monitor, Moon, Sun } from "lucide-react";
import { cn } from "@/lib/utils";

/** Theme lives in a class on <html> (next-themes), saved in localStorage, default = OS. */
export function ThemeProvider({ children }: { children: React.ReactNode }) {
  return (
    <NextThemes attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
      {children}
    </NextThemes>
  );
}

// true only in the browser: the stored theme is unknown during server render
const useMounted = () => useSyncExternalStore(() => () => {}, () => true, () => false);

const OPTIONS = [
  { value: "light", label: "Sáng", icon: Sun },
  { value: "dark", label: "Tối", icon: Moon },
  { value: "system", label: "Theo hệ thống", icon: Monitor },
] as const;

/** Expanded sidebar: 3-way segmented control. Collapsed: one button that cycles. */
export function ThemeToggle({ compact }: { compact: boolean }) {
  const { theme, setTheme } = useTheme();
  const mounted = useMounted();
  const current = mounted ? (theme ?? "system") : "system";
  const btn =
    "flex items-center justify-center rounded-md transition-colors duration-200 focus-visible:outline-2 focus-visible:outline-sidebar-ring";

  if (compact) {
    const i = OPTIONS.findIndex((o) => o.value === current);
    const next = OPTIONS[(i + 1) % OPTIONS.length];
    const Icon = OPTIONS[i].icon;
    return (
      <button
        onClick={() => setTheme(next.value)}
        className={cn(btn, "size-9 text-sidebar-foreground/75 hover:bg-sidebar-accent hover:text-sidebar-foreground")}
        title={`Giao diện: ${OPTIONS[i].label} (bấm để đổi)`}
        aria-label={`Giao diện ${OPTIONS[i].label}, bấm để chuyển sang ${next.label}`}
      >
        <Icon className="size-4" aria-hidden />
      </button>
    );
  }
  return (
    <div role="radiogroup" aria-label="Giao diện" className="flex gap-1 rounded-lg bg-sidebar-accent/50 p-1">
      {OPTIONS.map(({ value, label, icon: Icon }) => (
        <button
          key={value}
          role="radio"
          aria-checked={current === value}
          aria-label={label}
          title={label}
          onClick={() => setTheme(value)}
          className={cn(
            btn,
            "h-7 flex-1",
            current === value
              ? "bg-sidebar-primary text-sidebar-primary-foreground"
              : "text-sidebar-foreground/75 hover:text-sidebar-foreground",
          )}
        >
          <Icon className="size-3.5" aria-hidden />
        </button>
      ))}
    </div>
  );
}
