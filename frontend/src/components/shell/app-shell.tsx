"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { BrandLogo } from "@/components/brand-logo";
import { BalanceToggle, cn } from "@/components/ui";
import { CopilotLauncher } from "./copilot-launcher";
import { isActive, primaryNav, secondaryNav, type NavItem } from "./nav";

function Item({ item, pathname, layout }: { item: NavItem; pathname: string; layout: "side" | "bottom" }) {
  const active = isActive(pathname, item);
  const Icon = item.icon;
  if (layout === "bottom") {
    return (
      <Link href={item.href} aria-current={active ? "page" : undefined}
        className={cn("relative flex min-h-[var(--nav-h)] flex-1 flex-col items-center justify-center gap-1 text-[11px] font-semibold transition-colors", active ? "text-[var(--brand)]" : "text-[var(--muted)]")}>
        <span aria-hidden className={cn("absolute top-1.5 size-1.5 rounded-full bg-[var(--node)] transition-opacity", active ? "opacity-100" : "opacity-0")} />
        <Icon className="size-[22px]" strokeWidth={active ? 2.25 : 1.75} aria-hidden />
        {item.label}
      </Link>
    );
  }
  return (
    <Link href={item.href} aria-current={active ? "page" : undefined}
      className={cn("flex min-h-11 items-center gap-3 rounded-xl px-3 text-sm font-semibold transition-colors", active ? "bg-[var(--soft)] text-[var(--brand)]" : "text-[var(--muted)] hover:bg-[var(--soft)] hover:text-[var(--ink)]")}>
      <Icon className="size-5" strokeWidth={active ? 2.25 : 1.75} aria-hidden />
      {item.label}
      {active ? <span aria-hidden className="ml-auto size-1.5 rounded-full bg-[var(--node)]" /> : null}
    </Link>
  );
}

export function AppShell({ children, name }: { children: ReactNode; name: string }) {
  const pathname = usePathname();
  return (
    <div className="min-h-dvh bg-[var(--bg)] lg:pl-64">
      <a href="#main" className="skip-link">Skip to content</a>

      {/* Desktop sidebar */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-[var(--line)] bg-[var(--paper)] p-4 lg:flex">
        <div className="px-2 py-3"><BrandLogo href="/app" size="md" /></div>
        <nav aria-label="Primary" className="mt-4 grid gap-1">
          {primaryNav.map((i) => <Item key={i.href} item={i} pathname={pathname} layout="side" />)}
        </nav>
        <nav aria-label="More" className="mt-6 grid gap-1 border-t border-[var(--divider)] pt-4">
          {secondaryNav.map((i) => <Item key={i.href} item={i} pathname={pathname} layout="side" />)}
        </nav>
        <p className="mt-auto px-3 pb-1 text-xs text-[var(--muted)]">Signed in as <span className="font-semibold text-[var(--ink)]">{name}</span></p>
      </aside>

      {/* Mobile top bar */}
      <header className="safe-t sticky top-0 z-20 border-b border-[var(--line)] bg-[var(--paper)]/95 backdrop-blur lg:hidden">
        <div className="mx-auto flex h-14 max-w-2xl items-center justify-between px-4">
          <BrandLogo href="/app" variant="symbol" size="md" />
          <div className="flex items-center gap-1">
            <BalanceToggle />
            <Link href="/app/settings" aria-label="Settings and more" className="grid size-11 place-items-center rounded-xl hover:bg-[var(--soft)]">
              <span className="grid size-8 place-items-center rounded-full bg-[var(--ink)] text-sm font-bold text-[var(--paper)]">{name.slice(0, 1).toUpperCase()}</span>
            </Link>
          </div>
        </div>
      </header>

      {/* Desktop top strip */}
      <div className="sticky top-0 z-20 hidden h-14 items-center justify-end gap-2 border-b border-[var(--line)] bg-[var(--bg)]/90 px-8 backdrop-blur lg:flex">
        <BalanceToggle />
      </div>

      <main id="main" tabIndex={-1} className="pb-nav mx-auto w-full max-w-2xl px-4 py-5 outline-none lg:max-w-5xl lg:px-8 lg:pb-12 lg:pt-8">
        {children}
      </main>

      {/* Mobile bottom nav */}
      <nav aria-label="Primary" className="safe-b fixed inset-x-0 bottom-0 z-30 border-t border-[var(--line)] bg-[var(--paper)] lg:hidden">
        <div className="mx-auto flex max-w-2xl">
          {primaryNav.map((i) => <Item key={i.href} item={i} pathname={pathname} layout="bottom" />)}
        </div>
      </nav>

      <CopilotLauncher />
    </div>
  );
}
