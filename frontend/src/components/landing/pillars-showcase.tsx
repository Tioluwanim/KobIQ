"use client";

import { useEffect, useRef, useState } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { MotionConfig } from "motion/react";
import {
  AlertTriangle,
  CalendarCheck2,
  CheckCircle2,
  Lightbulb,
  PiggyBank,
  Shield,
  Smartphone,
  Wifi,
  Zap,
} from "lucide-react";
import {
  AffordabilityPreviewCard,
  OpportunityPreviewCard,
  SavingsGoalPreviewCard,
} from "@/components/product-cards";
import { naira } from "@/lib/finance";

const MANAGE_STEPS = [
  {
    step: "01",
    title: "Financial records",
    detail: "Log allowance, part-time income, recurring expenses, and minimum safety buffer.",
  },
  {
    step: "02",
    title: "Upcoming commitments",
    detail: "Track hostel rent, department dues, and shared bills on a 30-day lookahead.",
  },
  {
    step: "03",
    title: "Savings plans",
    detail: "Separate amounts you reported from payments confirmed through Novac.",
  },
  {
    step: "04",
    title: "Unified activity",
    detail: "Inspect every payment status, balance snapshot, and commitment in one timeline.",
  },
];

export function PillarsShowcase() {
  const sectionRef = useRef<HTMLDivElement>(null);
  const [purchaseCost, setPurchaseCost] = useState(12000);
  const [includeUnconfirmed, setIncludeUnconfirmed] = useState(false);

  // Deterministic preview calculation matching backend engine rules:
  // Firm balance = 28,500 - 12,000 upcoming dues - 4,000 weekly transport = 12,500 before purchase.
  const firmRemaining = 12500 - purchaseCost;
  const buffer = 5000;
  const verdict: "AFFORDABLE" | "TIGHT" | "NOT_AFFORDABLE" =
    firmRemaining < 0 ? "NOT_AFFORDABLE" : firmRemaining < buffer ? "TIGHT" : "AFFORDABLE";

  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);
    const mm = gsap.matchMedia();

    mm.add("(min-width: 768px) and (prefers-reduced-motion: no-preference)", () => {
      gsap.from(".manage-timeline-item", {
        opacity: 0,
        y: 28,
        stagger: 0.12,
        duration: 0.65,
        ease: "power2.out",
        scrollTrigger: {
          trigger: ".manage-timeline",
          start: "top 80%",
          once: true,
        },
      });
    });

    return () => mm.revert();
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <div id="pillars" ref={sectionRef} className="bg-white">
        {/* SCENE 5 — PROTECT */}
        <section
          id="how-it-works"
          aria-labelledby="how-it-works-title"
          className="scroll-mt-24 border-t border-[#e2e5ef] px-5 py-20 sm:px-8 lg:py-28"
        >
          <div className="mx-auto grid max-w-6xl items-center gap-12 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#e1f7f2] px-3 py-1 text-xs font-bold text-[#087568]">
                <Shield className="size-3.5" />
                05 · Protect
              </span>
              <h2
                id="how-it-works-title"
                className="font-heading mt-3 text-3xl font-extrabold tracking-tight text-[#10172a] sm:text-4xl"
              >
                Check what happens before you spend.
              </h2>
              <p className="mt-4 text-base leading-relaxed text-[#515a70]">
                KobIQ’s deterministic engine simulates your next 30 days using your recorded balance, recurring
                costs, and upcoming commitments. Missing data stays marked unknown—never hidden as ₦0—and
                unconfirmed future income isn’t relied on as cash in hand.
              </p>
              <ul className="mt-6 space-y-3 text-sm text-[#10172a]">
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-[#087568]" />
                  <span>Protects your minimum buffer before non-essential spending.</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-[#087568]" />
                  <span>Flags stale records older than 90 days for review.</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <AlertTriangle className="mt-0.5 size-4 shrink-0 text-[#4955c2]" />
                  <span>Separates moderated &amp; verified opportunities from unverified listings.</span>
                </li>
              </ul>
            </div>

            <div className="lg:col-span-6 space-y-4 rounded-3xl border border-[#e2e5ef] bg-[#f6f7fb] p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <label htmlFor="demo-cost" className="text-xs font-bold uppercase tracking-wider text-[#515a70]">
                  Test a purchase amount: {naira(purchaseCost)}
                </label>
                <button
                  type="button"
                  onClick={() => setIncludeUnconfirmed((v) => !v)}
                  className="text-xs font-bold text-[#4955c2] underline"
                >
                  {includeUnconfirmed ? "Hide hoped-for income note" : "What if I expect ₦15k later?"}
                </button>
              </div>
              <input
                id="demo-cost"
                type="range"
                min={2000}
                max={20000}
                step={1000}
                value={purchaseCost}
                onChange={(e) => setPurchaseCost(Number(e.target.value))}
                className="w-full accent-[#4955c2]"
              />
              <AffordabilityPreviewCard
                itemLabel="Planned Purchase"
                cost={purchaseCost}
                verdict={verdict}
                lowestProjected={firmRemaining}
                buffer={buffer}
                note={
                  includeUnconfirmed
                    ? "Firm verdict still excludes unconfirmed income (₦15,000 hoped-for), though your outlook would improve once received."
                    : "Computed from ₦28,500 balance minus ₦12,000 dues and ₦4,000 weekly transport over 30 days."
                }
              />
            </div>
          </div>
        </section>

        {/* SCENE 6 — MANAGE */}
        <section className="border-t border-[#e2e5ef] bg-[#f6f7fb] px-5 py-20 sm:px-8 lg:py-28">
          <div className="mx-auto max-w-6xl">
            <div className="max-w-2xl">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#edf0ff] px-3 py-1 text-xs font-bold text-[#4955c2]">
                <CalendarCheck2 className="size-3.5" />
                06 · Manage
              </span>
              <h2 className="font-heading mt-3 text-3xl font-extrabold tracking-tight text-[#10172a] sm:text-4xl">
                Every Naira and deadline, cleanly organised.
              </h2>
              <p className="mt-3 text-base text-[#515a70]">
                From allowances and transport expenses to Novac-verified payments, KobIQ keeps your manual ledger
                clear and accountable.
              </p>
            </div>

            <div className="manage-timeline mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {MANAGE_STEPS.map((item) => (
                <div
                  key={item.step}
                  className="manage-timeline-item flex flex-col justify-between rounded-2xl border border-[#e2e5ef] bg-white p-6 shadow-sm"
                >
                  <div>
                    <span className="font-heading text-xs font-extrabold tracking-widest text-[#4955c2]">
                      STEP {item.step}
                    </span>
                    <h3 className="font-heading mt-2 text-lg font-extrabold text-[#10172a]">{item.title}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-[#515a70]">{item.detail}</p>
                  </div>
                  <div className="mt-5 h-1 w-12 rounded-full bg-[#4955c2]/25" />
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* SCENE 7 — GROW */}
        <section className="border-t border-[#e2e5ef] bg-white px-5 py-20 sm:px-8 lg:py-28">
          <div className="mx-auto max-w-6xl">
            <div className="max-w-3xl">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#e1f7f2] px-3 py-1 text-xs font-bold text-[#087568]">
                <PiggyBank className="size-3.5" />
                07 · Grow &amp; Campus Services
              </span>
              <h2 className="font-heading mt-3 text-3xl font-extrabold tracking-tight text-[#10172a] sm:text-4xl">
                Save deliberately. Discover real student opportunities.
              </h2>
              <p className="mt-3 text-base text-[#515a70]">
                Build structured savings goals with weekly pace targets, explore campus deals and earning
                opportunities, and see upcoming utility services transparently.
              </p>
            </div>

            <div className="mt-10 grid gap-6 lg:grid-cols-3">
              <div className="space-y-4">
                <p className="text-xs font-bold uppercase tracking-wider text-[#087568]">Active · Savings Planning</p>
                <SavingsGoalPreviewCard
                  name="Semester Textbook & Lab Kit"
                  targetAmount={32000}
                  reportedAmount={14000}
                  confirmedAmount={8000}
                  targetDate="2027-02-20"
                />
              </div>

              <div className="space-y-4">
                <p className="text-xs font-bold uppercase tracking-wider text-[#4955c2]">
                  Active · Opportunities &amp; Earning
                </p>
                <OpportunityPreviewCard
                  title="Campus Tech Support Fellowship"
                  category="student_earning"
                  organiser="OAU ICT Center"
                  closesOn="2027-03-10"
                  verified={true}
                  feeAmount={null}
                />
              </div>

              <div className="rounded-2xl border border-[#e2e5ef] bg-[#f6f7fb] p-5">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-xs font-bold uppercase tracking-wider text-[#515a70]">Utility Services</p>
                  <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-bold text-amber-900">
                    Pending biller activation
                  </span>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-[#515a70]">
                  Airtime, mobile data, and electricity purchases will activate once Novac bill contracts and
                  operational prefunding are confirmed.
                </p>
                <div className="mt-4 grid grid-cols-3 gap-2.5 text-center text-xs">
                  {[
                    { label: "Airtime", Icon: Smartphone },
                    { label: "Mobile Data", Icon: Wifi },
                    { label: "Electricity", Icon: Zap },
                  ].map(({ label, Icon }) => (
                    <div
                      key={label}
                      className="rounded-xl border border-dashed border-[#cfd3e1] bg-white/80 p-3 text-[#515a70]"
                    >
                      <Icon className="mx-auto size-4 text-[#4955c2]" />
                      <p className="mt-1.5 font-bold text-[#10172a]">{label}</p>
                      <p className="text-[10px]">Coming soon</p>
                    </div>
                  ))}
                </div>
                <div className="mt-4 flex items-center gap-2 rounded-xl bg-white p-3 text-xs text-[#515a70] border border-[#e2e5ef]">
                  <Lightbulb className="size-4 shrink-0 text-[#4955c2]" />
                  <span>Savings checkout via Novac hosted payment is supported for test orders.</span>
                </div>
              </div>
            </div>
          </div>
        </section>
      </div>
    </MotionConfig>
  );
}
