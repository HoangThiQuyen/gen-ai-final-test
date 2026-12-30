import { AppShell } from "@/components/app-shell";

/** Every signed-in page shares the sidebar layout. /login lives outside this group. */
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return <AppShell>{children}</AppShell>;
}
