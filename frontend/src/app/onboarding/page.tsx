"use client";
import { useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
export default function Onboarding() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [profile, setProfile] = useState<{ institution?: string; study_level?: string; financial_aim?: string }>({});
  useEffect(() => {
    void api<{ institution?: string | null; study_level?: string | null; financial_aim?: string | null }>("/users/me")
      .then((value) => setProfile({
        institution: value.institution ?? "",
        study_level: value.study_level ?? "",
        financial_aim: value.financial_aim ?? "",
      }))
      .catch((x) => setError((x as Error).message));
  }, []);
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const v = Object.fromEntries(new FormData(e.currentTarget));
      await api("/users/me", {
        method: "PATCH",
        body: v,
      });
      location.assign("/app");
    }
    catch (x) { setError((x as Error).message); }
    finally { setBusy(false); }
  }
  return (
    <main className="mx-auto max-w-md px-5 py-16">
      <h1 className="text-3xl font-extrabold">Tell us about you</h1>
      <p className="mt-2 text-ink">Optional, and not treated as verified.</p>
      <form onSubmit={save} className="mt-6 space-y-3">
        <input name="institution" defaultValue={profile.institution} aria-label="Institution" placeholder="Institution, e.g. Obafemi Awolowo University" className="field" />
        <input name="study_level" defaultValue={profile.study_level} aria-label="Level" placeholder="Level" className="field" />
        <input name="financial_aim" defaultValue={profile.financial_aim} aria-label="Financial goal" placeholder="What are you saving for?" className="field" />
        <button disabled={busy} className="btn btn-main w-full">{busy ? "Saving…" : "Save and continue"}</button>
      </form>
      <a href="/app" className="mt-4 block underline">Skip for now</a>
      {error && <p role="alert" className="text-red-700">{error}</p>}
    </main>
  );
}
