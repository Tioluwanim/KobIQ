"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api";

export default function VerifyEmail() {
  const [token, setToken] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setToken(new URLSearchParams(window.location.hash.replace(/^#/, "")).get("token") ?? "");
  }, []);

  async function verify(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const password = String(new FormData(event.currentTarget).get("password"));
    setBusy(true);
    setMessage("");
    try {
      await api("/auth/verify-email", { token: token || String(new FormData(event.currentTarget).get("token")), password });
      setMessage("Email verified. You can now sign in.");
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-md px-5 py-16">
      <h1 className="text-3xl font-extrabold">Verify your email</h1>
      <form onSubmit={verify} className="mt-6 space-y-3">
        {!token && (
          <input name="token" required minLength={20} aria-label="Verification token" placeholder="Verification token from email" className="field" />
        )}
        <input name="password" type="password" required aria-label="Account password" placeholder="Account password" className="field" />
        <button disabled={busy} className="btn btn-main w-full">{busy ? "Verifying…" : "Verify email"}</button>
      </form>
      {message && <p role="status" className="mt-3">{message}</p>}
      <Link href="/login" className="mt-4 block underline">Go to sign in</Link>
    </main>
  );
}
