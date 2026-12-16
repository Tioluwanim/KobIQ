import Link from "next/link";
import { ArrowRight, Layers, Lock, PiggyBank, Shield } from "lucide-react";
import { BrandLogo } from "@/components/brand-logo";

const EXPERIENCE_PILLARS = [
  {
    name: "Protect",
    desc: "30-day affordability checks, minimum buffer protection, and honest unknown states.",
    Icon: Shield,
  },
  {
    name: "Manage",
    desc: "Manual financial records, commitments, Novac-verified checkouts, and unified activity.",
    Icon: Layers,
  },
  {
    name: "Grow",
    desc: "Structured savings goals and moderated student deals, grants, and earning opportunities.",
    Icon: PiggyBank,
  },
  {
    name: "Permissioned Data",
    desc: "Optional Mono bank connection with explicit consent, strict provenance, and instant unlink.",
    Icon: Lock,
  },
];

export function ClosingExperience() {
  return (
    <>
      {/* SCENE 9 — THE COMPLETE EXPERIENCE */}
      <section className="bg-[#f6f7fb] px-5 py-20 sm:px-8 lg:py-24">
        <div className="mx-auto max-w-6xl">
          <div className="text-center">
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#4955c2]">
              09 · The Complete Experience
            </p>
            <h2 className="font-heading mt-3 text-3xl font-extrabold tracking-tight text-[#10172a] sm:text-4xl">
              Four directions. One connected student platform.
            </h2>
          </div>

          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {EXPERIENCE_PILLARS.map(({ name, desc, Icon }) => (
              <div
                key={name}
                className="rounded-2xl border border-[#e2e5ef] bg-white p-6 shadow-[0_16px_44px_#222c6412]"
              >
                <div className="grid size-11 place-items-center rounded-xl bg-[#edf0ff] text-[#4955c2]">
                  <Icon className="size-5" />
                </div>
                <h3 className="font-heading mt-4 text-lg font-extrabold text-[#10172a]">{name}</h3>
                <p className="mt-2 text-sm leading-relaxed text-[#515a70]">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* SCENE 10 — CLOSING CALL TO ACTION */}
      <section className="bg-white px-5 py-20 sm:px-8">
        <div className="mx-auto max-w-5xl rounded-3xl bg-[#10172a] px-6 py-14 text-center text-white shadow-2xl sm:px-12 sm:py-16">
          <h2 className="font-heading text-3xl font-extrabold tracking-tight sm:text-5xl">
            Take control of what comes next.
          </h2>
          <p className="mx-auto mt-4 max-w-xl text-base leading-relaxed text-[#bec6dc] sm:text-lg">
            Manage your financial life, access useful services and discover opportunities with KobIQ.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3.5">
            <Link href="/register" className="btn btn-brand px-7 text-base">
              Create free account
              <ArrowRight className="size-4" />
            </Link>
            <Link
              href="/login"
              className="btn border border-white/20 bg-white/5 px-7 text-base text-white hover:bg-white/15"
            >
              Sign in
            </Link>
          </div>
        </div>
      </section>

      {/* FOOTER */}
      <footer className="border-t border-[#e2e5ef] bg-[#f6f7fb] px-5 py-10 sm:px-8">
        <div className="mx-auto flex max-w-6xl flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <BrandLogo surface="light" size="sm" />
            <p className="mt-3 max-w-md text-xs leading-relaxed text-[#515a70]">
              KobIQ is a student financial services and opportunity platform. KobIQ is not a bank, does not hold
              customer deposits, and does not operate a customer wallet.
            </p>
          </div>
          <nav aria-label="Footer" className="flex flex-wrap gap-5 text-sm font-semibold text-[#515a70]">
            <Link href="/login" className="hover:text-[#10172a]">
              Sign in
            </Link>
            <Link href="/register" className="hover:text-[#10172a]">
              Register
            </Link>
            <Link href="/terms" className="hover:text-[#10172a]">
              Terms
            </Link>
            <Link href="/cookies" className="hover:text-[#10172a]">
              Cookies
            </Link>
            <Link href="/privacy" className="hover:text-[#10172a]">
              Privacy
            </Link>
          </nav>
        </div>
      </footer>
    </>
  );
}

