"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { BrandLogo } from "@/components/brand-logo";
import { api, errorStatus, hasSession } from "@/lib/api";

const STUDY_LEVELS = ["100 Level", "200 Level", "300 Level", "400 Level", "500 Level", "600 Level", "Postgraduate", "Other / prefer not to say"];
type Profile = { institution: string; study_level: string; financial_aim: string };

export default function Onboarding() {
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [profile, setProfile] = useState<Profile>({ institution: "", study_level: "", financial_aim: "" });

  useEffect(() => {
    let active = true;
    if (!hasSession()) { window.location.replace("/login?from=/onboarding"); return; }
    api<{ institution?: string | null; study_level?: string | null; financial_aim?: string | null }>("/users/me")
      .then((value) => {
        if (!active) return;
        setProfile({
          institution: value.institution ?? "",
          study_level: value.study_level ?? "",
          financial_aim: value.financial_aim ?? "",
        });
      })
      .catch((cause) => {
        if (active && errorStatus(cause) === 401) { window.location.replace("/login?reason=expired"); return; }
        if (active) setError(cause instanceof Error ? cause.message : "We could not load your profile.");
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setSuccess("");
    try {
      await api("/users/me", { method: "PATCH", body: profile });
      setSuccess("Your student details have been saved.");
      window.location.assign("/app");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Your details could not be saved. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-mist px-5 py-12">
      <section className="w-full max-w-lg rounded-3xl border border-[#e2e5ef] bg-white p-6 shadow-sm sm:p-8">
        <BrandLogo />
        <p className="mt-6 text-xs font-bold uppercase tracking-[0.18em] text-[#4955c2]">A little about you</p>
        <h1 className="mt-2 text-3xl font-extrabold text-[#10172a]">Set up your student profile</h1>
        <p className="mt-2 text-sm leading-relaxed text-[#515a70]">These details are optional. They help organise your experience and are not treated as verified information.</p>

        <form onSubmit={save} className="mt-7 space-y-4">
          <label htmlFor="institution" className="block text-sm font-semibold text-[#10172a]">
            Institution
            <input id="institution" name="institution" maxLength={100} value={profile.institution} onChange={(event) => setProfile({ ...profile, institution: event.target.value })} placeholder="e.g. Obafemi Awolowo University" className="field mt-1" />
          </label>
          <label htmlFor="study-level" className="block text-sm font-semibold text-[#10172a]">
            Current study level
            <select id="study-level" name="study_level" value={profile.study_level} onChange={(event) => setProfile({ ...profile, study_level: event.target.value })} className="field mt-1">
              <option value="">Choose your level (optional)</option>
              {profile.study_level && !STUDY_LEVELS.includes(profile.study_level) && <option value={profile.study_level}>Current: {profile.study_level}</option>}
              {STUDY_LEVELS.map((level) => <option key={level} value={level}>{level}</option>)}
            </select>
          </label>
          <label htmlFor="financial-aim" className="block text-sm font-semibold text-[#10172a]">
            What are you working towards?
            <input id="financial-aim" name="financial_aim" maxLength={100} value={profile.financial_aim} onChange={(event) => setProfile({ ...profile, financial_aim: event.target.value })} placeholder="e.g. Save for a laptop or rent" className="field mt-1" />
          </label>
          {error && <p role="alert" className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
          {success && <p role="status" className="rounded-xl bg-mint p-3 text-sm text-[#087568]">{success}</p>}
          <button disabled={busy || loading} className="btn btn-main w-full disabled:cursor-not-allowed disabled:opacity-60">
            {loading ? "Loading your profile…" : busy ? "Saving…" : "Save and continue"}
          </button>
        </form>
        <Link href="/app" className="mt-4 block text-center text-sm font-semibold text-[#4955c2] underline">Skip for now</Link>
      </section>
    </main>
  );
}
