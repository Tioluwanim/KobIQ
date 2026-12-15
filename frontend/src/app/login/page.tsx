"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { recoverRedirect, signInWithEmail, signInWithGoogle, type Session } from "@/lib/auth/auth-service";
export default function Login() {
  const [error, setError] = useState(""); const [busy, setBusy] = useState(false);
  async function run(task: () => Promise<Session | null>) {
    setBusy(true); setError("");
    try { if (await task()) location.assign("/app"); } catch (e) { setError((e as Error).message); }
    setBusy(false);
  }
  useEffect(() => {
    void recoverRedirect()
      .then((session) => { if (session) location.assign("/app"); })
      .catch((e) => setError((e as Error).message));
  }, []);
  return (
    <main className="mx-auto max-w-md px-5 py-16">
      <h1 className="text-3xl font-extrabold">Sign in to KobIQ</h1>
      <form className="mt-6 space-y-3" onSubmit={e => { e.preventDefault(); const f = new FormData(e.currentTarget); run(() => signInWithEmail({ email: String(f.get("email")), password: String(f.get("password")) })); }}>
        <input name="email" type="email" required aria-label="Email" placeholder="Email" className="field" />
        <input name="password" type="password" required aria-label="Password" placeholder="Password" className="field" />
        <button disabled={busy} className="btn btn-main w-full">Sign in</button>
      </form>
      <button disabled={busy} onClick={() => run(signInWithGoogle)} className="btn btn-alt mt-3 w-full">Continue with Google</button>
      {error && <p role="alert" className="mt-3 text-red-700">{error}</p>}
      <Link href="/reset" className="mt-4 block underline">Forgot password?</Link>
      <Link href="/register" className="mt-4 block underline">Create an account</Link>
    </main>
  );
}
