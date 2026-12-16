"use client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { BrandLogo } from "@/components/brand-logo";
import { AppShell } from "@/components/shell/app-shell";
import { BalanceVisibilityProvider, Button, ErrorState, ToastProvider } from "@/components/ui";
import { clearSession, errorStatus, hasSession } from "@/lib/api";
import { useMe } from "@/lib/queries";

function Splash() {
  return (
    <div role="status" aria-label="Loading KobIQ" className="grid min-h-dvh place-items-center bg-[var(--bg)]">
      <div className="grid justify-items-center gap-4">
        <BrandLogo href={null} variant="symbol" size="lg" priority />
        <div className="skeleton h-1.5 w-24 rounded-full" />
      </div>
    </div>
  );
}

function Gate({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const me = useMe();
  const signedOut = typeof window !== "undefined" && !hasSession();
  const expired = me.isError && errorStatus(me.error) === 401;

  useEffect(() => {
    if (signedOut || expired) {
      clearSession();
      router.replace(`/login?reason=${expired ? "expired" : "signin"}&from=${encodeURIComponent(pathname)}`);
    }
  }, [signedOut, expired, router, pathname]);

  if (signedOut || expired || me.isPending) return <Splash />;
  if (me.isError || !me.data)
    return (
      <main className="mx-auto grid min-h-dvh max-w-md place-items-center p-6">
        <div className="grid gap-4">
          <ErrorState title="Can't open your account" message={me.error?.message} onRetry={() => void me.refetch()} />
          <Button variant="alt" onClick={() => { clearSession(); router.replace("/login"); }}>Back to sign in</Button>
        </div>
      </main>
    );
  return <AppShell name={me.data.first_name}>{children}</AppShell>;
}

export default function AppLayout({ children }: { children: ReactNode }) {
  const [client] = useState(() => new QueryClient({ defaultOptions: { queries: { staleTime: 30_000, refetchOnWindowFocus: false } } }));
  return (
    <QueryClientProvider client={client}>
      <ToastProvider>
        <BalanceVisibilityProvider>
          <Gate>{children}</Gate>
        </BalanceVisibilityProvider>
      </ToastProvider>
    </QueryClientProvider>
  );
}
