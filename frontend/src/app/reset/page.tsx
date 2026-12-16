"use client";
import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
export default function Reset() {
  const [sent, setSent] = useState(false);
  const [message, setMessage] = useState("");
  const [token, setToken] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const value = new URLSearchParams(window.location.hash.replace(/^#/, "")).get("token");
    if (value) {
      setToken(value);
      window.history.replaceState(window.history.state, "", window.location.pathname);
      setSent(true);
    }
  }, []);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const v = Object.fromEntries(new FormData(e.currentTarget));
    setBusy(true);
    setMessage("");
    try {
      if (!sent) {
        await api("/auth/password/forgot", { email: v.email });
        setSent(true);
        setMessage("If the address can receive mail, a reset link is on its way.");
      } else {
        await api("/auth/password/reset", { token: token || v.token, new_password: v.new_password });
        setMessage("Password reset. You can now sign in.");
        setTimeout(() => { location.assign("/login"); }, 800);
      }
    } catch (x) {
      setMessage((x as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="mx-auto max-w-md px-5 py-16">
      <h1 className="text-3xl font-extrabold">Reset your password</h1>
      <form onSubmit={submit} className="mt-6 space-y-3">
        {!sent && <input name="email" type="email" required aria-label="Email" placeholder="Email" className="field" />}
        {sent && (
          <>
            {!token && <input name="token" required minLength={20} aria-label="Reset token" placeholder="Reset token from email" className="field" />}
            <input name="new_password" type="password" minLength={10} required aria-label="New password" placeholder="New password" className="field" />
          </>
        )}
        <button disabled={busy} className="btn btn-main w-full">{busy ? "Please wait…" : sent ? "Set new password" : "Send reset link"}</button>
      </form>
      <p role="status" className="mt-3">{message}</p>
      <Link href="/login" className="mt-4 block underline">Back to sign in</Link>
    </main>
  );
}
