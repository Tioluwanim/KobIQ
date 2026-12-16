"use client";
import { useSyncExternalStore } from "react";

/**
 * Cookie / local-storage consent. Stored in localStorage (it holds no personal or financial data).
 * Categories:
 *  - necessary: always on (sign-in session, security). Not toggleable.
 *  - functional: optional interface preferences (e.g. "hide amounts"). Off until the user opts in.
 *  - analytics / marketing: NOT offered because KobIQ does not use them. If analytics is ever added it must
 *    bump CONSENT_VERSION, appear here, and load only after `analytics === true`.
 */
export const CONSENT_VERSION = 1;
const KEY = "kobiq_consent";

export type Consent = { version: number; decidedAt: string; functional: boolean };

let cache: Consent | null | undefined;
const listeners = new Set<() => void>();

function read(): Consent | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const c = JSON.parse(raw) as Consent;
    // A decision made under an older policy version is treated as undecided so the user is asked again.
    return c.version === CONSENT_VERSION && typeof c.functional === "boolean" ? c : null;
  } catch { return null; }
}
function snapshot() { if (cache === undefined) cache = read(); return cache; }
function emit() { listeners.forEach((l) => l()); }

export function saveConsent(functional: boolean) {
  const c: Consent = { version: CONSENT_VERSION, decidedAt: new Date().toISOString(), functional };
  try { localStorage.setItem(KEY, JSON.stringify(c)); } catch { /* storage blocked: the choice lasts for this page view only */ }
  cache = c;
  if (!functional) clearOptionalStorage();
  emit();
}
/** Withdrawing consent removes what optional categories stored. */
export function clearOptionalStorage() {
  try { localStorage.removeItem("kobiq_hide_amounts"); } catch { /* ignore */ }
}
export function reopenConsent() { try { localStorage.removeItem(KEY); } catch { /* ignore */ } cache = null; emit(); }

export function useConsent() {
  return useSyncExternalStore(
    (cb) => { listeners.add(cb); return () => listeners.delete(cb); },
    snapshot,
    () => undefined, // server snapshot: unknown, so nothing flashes before hydration
  );
}
/** true only when the user has actively allowed functional storage. */
export const canStoreFunctional = () => snapshot()?.functional === true;
