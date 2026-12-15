import { api } from "@/lib/api";
import { getApp, getApps, initializeApp } from "firebase/app";
import { getAuth, getRedirectResult, GoogleAuthProvider, signInWithPopup, signInWithRedirect, signOut as fbSignOut, type User } from "firebase/auth";

export type Session = { email: string; access_token: string; refresh_token: string };
export class AuthError extends Error {}


function firebaseAuth() {
  const config = {
    apiKey: process.env.NEXT_PUBLIC_FIREBASE_API_KEY,
    authDomain: process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN,
    projectId: process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID,
    storageBucket: process.env.NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET,
    messagingSenderId: process.env.NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID,
    appId: process.env.NEXT_PUBLIC_FIREBASE_APP_ID,
  };
  if (!config.apiKey) throw new AuthError("Google sign-in isn’t configured yet.");
  return getAuth(getApps().length ? getApp() : initializeApp(config));
}

// Temporary backend contract. Re-check against the real OpenAPI spec.
const start = async (path: string, body: unknown) => {
  const pair = await api<{ access_token: string; refresh_token: string }>(path, body);
  sessionStorage.setItem("kobiq_access", pair.access_token);
  sessionStorage.setItem("kobiq_refresh", pair.refresh_token);
  return { email: "", access_token: pair.access_token, refresh_token: pair.refresh_token };
};
const exchangeFirebaseToken = (id_token: string) => start("/auth/firebase", { id_token });
export const registerWithEmail = async (v: {
  first_name: string;
  last_name: string;
  email: string;
  phone_number: string;
  password: string;
}) => api<{ message: string }>("/auth/register", v);
export const signInWithEmail = (v: { email: string; password: string }) => start("/auth/login", v);
const complete = async (user: User) => exchangeFirebaseToken(await user.getIdToken());

function explain(e: unknown): Error {
  if (e instanceof AuthError) return e;
  if (!(e as { code?: string }).code) return e as Error;
  const code = (e as { code?: string }).code;
  if (code === "auth/popup-closed-by-user" || code === "auth/cancelled-popup-request") return new AuthError("Sign-in was cancelled. Try again when you’re ready.");
  if (code === "auth/account-exists-with-different-credential") return new AuthError("This email already has an account. Sign in the original way first.");
  if (code === "auth/unauthorized-domain") return new AuthError("This domain isn’t authorised in Firebase.");
  return new AuthError("Google sign-in failed. Check your connection and try again.");
}

export async function signInWithGoogle(): Promise<Session | null> {
  try {
    const auth = firebaseAuth();
    const provider = new GoogleAuthProvider();
    try {
      return await complete((await signInWithPopup(auth, provider)).user);
    } catch (e) {
      const code = (e as { code?: string }).code;
      if (code !== "auth/popup-blocked" && code !== "auth/operation-not-supported-in-this-environment") throw e;
      await signInWithRedirect(auth, provider);
      return null;
    }
  } catch (e) { throw explain(e); }
}
export async function recoverRedirect(): Promise<Session | null> {
  if (!process.env.NEXT_PUBLIC_FIREBASE_API_KEY) return null;
  try {
    const result = await getRedirectResult(firebaseAuth());
    return result ? await complete(result.user) : null;
  } catch (e) { throw explain(e); }
}
export async function signOut() {
  const refreshToken = sessionStorage.getItem("kobiq_refresh");
  if (refreshToken) await api("/auth/logout", { refresh_token: refreshToken }).catch(() => undefined);
  sessionStorage.removeItem("kobiq_access");
  sessionStorage.removeItem("kobiq_refresh");
  if (process.env.NEXT_PUBLIC_FIREBASE_API_KEY) await fbSignOut(firebaseAuth());
}

export async function linkGoogle() {
  const { user } = await signInWithPopup(firebaseAuth(), new GoogleAuthProvider());
  await api("/auth/firebase/link", { id_token: await user.getIdToken() });
}
