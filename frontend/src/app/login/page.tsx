"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { BrandLogo } from "@/components/brand-logo";
import { safeAppPath } from "@/lib/safe-redirect";
import { recoverRedirect, signInWithEmail, signInWithGoogle, type Session } from "@/lib/auth/auth-service";

function destination() {
  return safeAppPath(new URLSearchParams(window.location.search).get("from"));
}

export default function Login() {
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(task: () => Promise<Session | null>) {
    setBusy(true);
    setError("");
    try {
      const session = await task();
      if (session) window.location.assign(destination());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Sign-in failed. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (new URLSearchParams(window.location.search).get("reason") === "expired") setNotice("Your session ended. Sign in again to continue.");
  }, []);

  useEffect(() => {
    let active = true;
    setBusy(true);
    recoverRedirect()
      .then((session) => {
        if (active && session) window.location.assign(destination());
      })
      .catch((cause) => {
        if (active) setError(cause instanceof Error ? cause.message : "Google sign-in could not be completed.");
      })
      .finally(() => {
        if (active) setBusy(false);
      });
    return () => { active = false; };
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await run(() => signInWithEmail({
      email: String(form.get("email") ?? "").trim(),
      password: String(form.get("password") ?? ""),
    }));
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-mist px-5 py-12">
      <section className="w-full max-w-md rounded-3xl border border-[#e2e5ef] bg-white p-6 shadow-sm sm:p-8">
        <BrandLogo size="lg" />
        <p className="mt-7 text-xs font-bold uppercase tracking-[0.18em] text-[#4955c2]">Welcome back</p>
        <h1 className="mt-2 text-3xl font-extrabold text-[#10172a]">Sign in to KobIQ</h1>
        <p className="mt-2 text-sm leading-relaxed text-[#515a70]">Pick up where you left off with your records, plans and opportunities.</p>

        {notice ? <p role="status" className="mt-4 rounded-xl bg-[#edf0ff] p-3 text-sm text-[#3b47ae]">{notice}</p> : null}

        <form className="mt-7 space-y-4" onSubmit={submit}>
          <label htmlFor="login-email" className="block text-sm font-semibold text-[#10172a]">
            Email address
            <input id="login-email" name="email" type="email" autoComplete="email" required className="field mt-1" />
          </label>
          <label htmlFor="login-password" className="block text-sm font-semibold text-[#10172a]">
            Password
            <input id="login-password" name="password" type="password" autoComplete="current-password" required className="field mt-1" />
          </label>
          <div className="text-right">
            <Link href="/reset" className="text-sm font-semibold text-[#4955c2] underline underline-offset-2">Forgot password?</Link>
          </div>
          <button disabled={busy} className="btn btn-main w-full disabled:cursor-not-allowed disabled:opacity-60">
            {busy ? "Signing you in…" : "Sign in"}
          </button>
        </form>

        <div className="my-5 flex items-center gap-3 text-xs text-[#7a8295]">
          <span className="h-px flex-1 bg-[#e2e5ef]" />or<span className="h-px flex-1 bg-[#e2e5ef]" />
        </div>
        <button disabled={busy} onClick={() => void run(signInWithGoogle)} className="btn btn-alt w-full disabled:cursor-not-allowed disabled:opacity-60">
          Continue with Google
        </button>

        {error && <p role="alert" aria-live="assertive" className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
        <p className="mt-6 text-center text-sm text-[#515a70]">
          New to KobIQ? <Link href="/register" className="font-bold text-[#4955c2] underline underline-offset-2">Create an account</Link>
        </p>
      </section>
    </main>
  );
}
