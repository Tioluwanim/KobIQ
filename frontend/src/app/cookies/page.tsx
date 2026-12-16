import Link from "next/link";
import { BrandLogo } from "@/components/brand-logo";
import { CookiePreferencesCard } from "@/components/consent/cookie-preferences";

export const metadata = { title: "Cookies and storage — KobIQ" };

export default function CookiesPage() {
  return (
    <main className="mx-auto grid max-w-2xl gap-6 px-5 py-10">
      <BrandLogo />
      <header>
        <h1 className="text-3xl font-extrabold text-[var(--ink)]">Cookies and storage</h1>
        <p className="mt-2 text-sm text-[var(--muted)]">What KobIQ keeps in your browser, and what you can switch off.</p>
      </header>
      <CookiePreferencesCard />
      <section className="grid gap-2 text-sm text-[var(--muted)]">
        <h2 className="text-lg font-extrabold text-[var(--ink)]">What is stored today</h2>
        <ul className="list-disc pl-5">
          <li><b className="text-[var(--ink)]">Sign-in session</b> (necessary): kept in your browser tab&apos;s session storage until you sign out or close the tab.</li>
          <li><b className="text-[var(--ink)]">Google sign-in</b> (necessary, only if you use it): the sign-in provider keeps its own sign-in state in your browser.</li>
          <li><b className="text-[var(--ink)]">Bank connection window</b>: if you choose to connect a bank, the connection provider&apos;s window loads from its own site at that moment.</li>
          <li><b className="text-[var(--ink)]">Hide-amounts choice</b> (functional): only saved if you allow functional preferences.</li>
          <li><b className="text-[var(--ink)]">Your cookie choice</b>: saved on this device so we don&apos;t ask every visit.</li>
        </ul>
      </section>
      <Link href="/" className="text-sm font-bold text-[var(--brand)]">← Back to KobIQ</Link>
    </main>
  );
}
