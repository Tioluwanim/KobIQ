"use client";

import { useState } from "react";
import { motion, MotionConfig } from "motion/react";
import { CheckCircle2, FileEdit, Landmark, Lock, RefreshCw, ShieldCheck } from "lucide-react";
import { BankConnectionPreviewCard } from "@/components/product-cards";

const MONO_STEPS = [
  { n: "1", title: "Choose Connect Your Bank", desc: "Optional entry from Connected Banks or Dashboard." },
  { n: "2", title: "Review clear consent", desc: "See scopes, usage, sync rules, and how to revoke." },
  { n: "3", title: "Authenticate via Mono", desc: "Select your Nigerian bank securely inside Mono." },
  { n: "4", title: "Backend verification", desc: "KobIQ exchanges the auth code server-side." },
  { n: "5", title: "Permissioned sync", desc: "Transactions appear separately from manual records." },
];

export function ConnectBankScene() {
  const [mode, setMode] = useState<"mono" | "manual">("mono");

  return (
    <MotionConfig reducedMotion="user">
      <section
        id="connect-bank"
        className="dark-theme border-t border-white/10 bg-[#10172a] px-5 py-20 text-[#f0f2ff] sm:px-8 lg:py-28"
      >
        <div className="mx-auto max-w-6xl">
          <div className="grid items-start gap-12 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[#83e2d1]/30 bg-[#153e3d] px-3 py-1 text-xs font-bold text-[#83e2d1]">
                <Landmark className="size-3.5" />
                08 · Optional Bank Connection
              </span>
              <h2 className="font-heading mt-3 text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
                Connect your bank when you want. Keep manual entry always.
              </h2>
              <p className="mt-4 text-base leading-relaxed text-[#bec6dc]">
                Bank connection is powered by Mono and is completely optional. Whether you link a bank account or
                log everything manually, every core KobIQ tool stays available.
              </p>

              {/* Explicit security notice */}
              <div className="mt-6 flex items-start gap-3 rounded-2xl border border-[#83e2d1]/25 bg-[#153e3d]/60 p-4 text-sm">
                <Lock className="mt-0.5 size-5 shrink-0 text-[#83e2d1]" />
                <div>
                  <p className="font-bold text-white">KobIQ never collects bank passwords, PINs, or OTPs.</p>
                  <p className="mt-1 text-xs text-[#bec6dc]">
                    You authenticate directly through Mono with explicit consent, and you can disconnect and revoke
                    sync at any time.
                  </p>
                </div>
              </div>

              {/* 5-step sequence */}
              <ol className="mt-6 space-y-3">
                {MONO_STEPS.map((s) => (
                  <li key={s.n} className="flex items-start gap-3 text-sm">
                    <span className="grid size-6 shrink-0 place-items-center rounded-full bg-[#4955c2] text-xs font-extrabold text-white">
                      {s.n}
                    </span>
                    <div>
                      <span className="font-bold text-white">{s.title}</span>{" "}
                      <span className="text-[#bec6dc]">— {s.desc}</span>
                    </div>
                  </li>
                ))}
              </ol>
            </div>

            <div className="lg:col-span-6">
              <div className="rounded-3xl border border-[#354059] bg-[#192238] p-5 shadow-2xl sm:p-6">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#354059] pb-4">
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => setMode("mono")}
                      className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold transition-colors ${
                        mode === "mono" ? "bg-[#4955c2] text-white" : "bg-[#10172a] text-[#bec6dc] hover:text-white"
                      }`}
                    >
                      <RefreshCw className="size-3.5" />
                      With Mono Connected
                    </button>
                    <button
                      type="button"
                      onClick={() => setMode("manual")}
                      className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold transition-colors ${
                        mode === "manual" ? "bg-[#087568] text-white" : "bg-[#10172a] text-[#bec6dc] hover:text-white"
                      }`}
                    >
                      <FileEdit className="size-3.5" />
                      Manual Only Mode
                    </button>
                  </div>
                </div>

                <motion.div
                  key={mode}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.2 }}
                  className="mt-5 space-y-4"
                >
                  {mode === "mono" ? (
                    <>
                      <div className="root">
                        <BankConnectionPreviewCard
                          institution="Access Bank"
                          maskedNumber="•••• 9104"
                          accountType="Student Savings"
                          availability="AVAILABLE"
                          lastSynced="2 mins ago"
                        />
                      </div>
                      <div className="rounded-2xl border border-[#354059] bg-[#10172a] p-4 text-xs space-y-2.5">
                        <div className="flex items-center justify-between text-[#bec6dc]">
                          <span className="font-bold text-white">Permissioned Transactions</span>
                          <span className="rounded-full bg-[#29335e] px-2 py-0.5 text-[10px] font-bold text-[#aeb6ff]">
                            Source: MONO
                          </span>
                        </div>
                        <div className="flex justify-between rounded-xl bg-[#192238] p-3">
                          <span>Allowance Transfer · NIP</span>
                          <span className="font-bold text-[#83e2d1]">+₦35,000.00</span>
                        </div>
                        <div className="flex justify-between rounded-xl bg-[#192238] p-3">
                          <span>POS Campus Bookshop</span>
                          <span className="font-bold text-white">-₦4,200.00</span>
                        </div>
                        <p className="flex items-center gap-1.5 text-[11px] text-[#bec6dc]">
                          <ShieldCheck className="size-3.5 text-[#83e2d1]" />
                          Manual records remain untouched and never overwritten.
                        </p>
                      </div>
                    </>
                  ) : (
                    <div className="rounded-2xl border border-[#354059] bg-[#10172a] p-5 text-sm space-y-3">
                      <div className="flex items-center gap-2 text-[#83e2d1]">
                        <CheckCircle2 className="size-5" />
                        <p className="font-heading font-extrabold text-white">
                          100% Functional Without Any Bank Link
                        </p>
                      </div>
                      <p className="text-xs leading-relaxed text-[#bec6dc]">
                        Skip bank connection during onboarding or anytime. Record your balance, allowance, expenses,
                        commitments, savings goals, opportunities, and Novac checkouts manually.
                      </p>
                      <div className="grid grid-cols-2 gap-2.5 pt-2 text-xs">
                        {["Balance snapshots", "Income & expenses", "30-day affordability", "Savings & opportunities"].map(
                          (f) => (
                            <div key={f} className="rounded-xl border border-[#354059] bg-[#192238] p-2.5 font-semibold">
                              ✓ {f}
                            </div>
                          )
                        )}
                      </div>
                    </div>
                  )}
                </motion.div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </MotionConfig>
  );
}

