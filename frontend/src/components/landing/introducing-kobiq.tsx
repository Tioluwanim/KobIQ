"use client";

import { useState } from "react";
import { motion, MotionConfig } from "motion/react";
import {
  Activity,
  BarChart3,
  CreditCard,
  Landmark,
  LayoutDashboard,
  PiggyBank,
  Search,
} from "lucide-react";
import {
  AffordabilityPreviewCard,
  BankConnectionPreviewCard,
  OpportunityPreviewCard,
  PaymentStatusPreviewCard,
  SavingsGoalPreviewCard,
} from "@/components/product-cards";
import { naira } from "@/lib/finance";

type ShowcaseTab =
  | "Dashboard"
  | "Finances"
  | "Savings"
  | "Opportunities"
  | "Payments"
  | "Activity"
  | "Connected Banking";

const TABS: { id: ShowcaseTab; icon: typeof LayoutDashboard; caption: string }[] = [
  { id: "Dashboard", icon: LayoutDashboard, caption: "Cash position, savings pace & upcoming alerts" },
  { id: "Finances", icon: BarChart3, caption: "Manual balance, income, expenses & 30-day affordability" },
  { id: "Savings", icon: PiggyBank, caption: "Self-reported vs Novac-confirmed separation" },
  { id: "Opportunities", icon: Search, caption: "Moderated campus deals, gigs & scholarships" },
  { id: "Payments", icon: CreditCard, caption: "Novac hosted checkout & server verification" },
  { id: "Activity", icon: Activity, caption: "Unified ledger across records, savings & payments" },
  { id: "Connected Banking", icon: Landmark, caption: "Optional read-only Mono accounts & transactions" },
];

export function IntroducingKobiq() {
  const [active, setActive] = useState<ShowcaseTab>("Dashboard");

  return (
    <MotionConfig reducedMotion="user">
      <section id="meet-kobiq" className="bg-[#f6f7fb] px-5 py-20 sm:px-8 lg:py-28">
        <div className="mx-auto max-w-6xl">
          <div className="max-w-3xl">
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#4955c2]">
              04 · Introducing KobIQ
            </p>
            <h2 className="font-heading mt-3 text-3xl font-extrabold tracking-tight text-[#10172a] sm:text-4xl lg:text-5xl">
              Meet KobIQ. Finance, with intelligence.
            </h2>
            <p className="mt-4 text-base leading-relaxed text-[#515a70] sm:text-lg">
              Explore the actual product modules below. Every figure shown here is an illustrative example—your
              real workspace starts with your own records or optional bank connection.
            </p>
          </div>

          {/* Interactive Product Explorer */}
          <div className="mt-10 rounded-3xl border border-[#e2e5ef] bg-white p-4 shadow-[0_16px_44px_#222c6412] sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e2e5ef] pb-4">
              <div className="flex flex-wrap gap-2" role="tablist" aria-label="KobIQ product modules">
                {TABS.map((t) => {
                  const Icon = t.icon;
                  const isCurrent = active === t.id;
                  return (
                    <button
                      key={t.id}
                      type="button"
                      role="tab"
                      aria-selected={isCurrent}
                      onClick={() => setActive(t.id)}
                      className={`inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-xs font-bold transition-colors sm:text-sm ${
                        isCurrent
                          ? "bg-[#10172a] text-white"
                          : "bg-[#f6f7fb] text-[#515a70] hover:bg-[#edf0ff] hover:text-[#10172a]"
                      }`}
                    >
                      <Icon className="size-4" />
                      {t.id}
                    </button>
                  );
                })}
              </div>
              <span className="rounded-full bg-[#edf0ff] px-3 py-1 text-[11px] font-bold text-[#4955c2]">
                Illustrative preview · Not live data
              </span>
            </div>

            <motion.div
              key={active}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.25 }}
              className="mt-6"
            >
              <p className="mb-4 text-sm font-semibold text-[#515a70]">
                {TABS.find((t) => t.id === active)?.caption}
              </p>

              {active === "Dashboard" && (
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="rounded-2xl bg-[#10172a] p-6 text-white">
                    <p className="text-xs font-semibold uppercase tracking-wider text-[#bec6dc]">
                      Reported Cash Snapshot
                    </p>
                    <p className="font-heading mt-2 text-3xl font-extrabold">{naira(28500)}</p>
                    <p className="mt-1 text-xs text-[#83e2d1]">Updated today · Manual balance</p>
                    <div className="mt-5 grid grid-cols-2 gap-3 border-t border-white/10 pt-4 text-xs">
                      <div>
                        <p className="text-[#bec6dc]">Upcoming (30d)</p>
                        <p className="mt-0.5 text-base font-bold text-white">{naira(12000)}</p>
                      </div>
                      <div>
                        <p className="text-[#bec6dc]">Available buffer</p>
                        <p className="mt-0.5 text-base font-bold text-[#83e2d1]">{naira(5000)}</p>
                      </div>
                    </div>
                  </div>
                  <SavingsGoalPreviewCard
                    name="Laptop Repair Fund"
                    targetAmount={45000}
                    reportedAmount={18000}
                    confirmedAmount={10000}
                    targetDate="2027-03-15"
                  />
                </div>
              )}

              {active === "Finances" && (
                <div className="grid gap-4 md:grid-cols-2">
                  <AffordabilityPreviewCard
                    itemLabel="Used Graphic Tablet"
                    cost={14000}
                    verdict="TIGHT"
                    lowestProjected={2500}
                    buffer={5000}
                    note="Lowest projected balance dips below your ₦5,000 minimum buffer after Friday's faculty dues."
                  />
                  <div className="rounded-2xl border border-[#e2e5ef] bg-[#f6f7fb] p-5 space-y-2.5 text-sm">
                    <p className="font-heading font-extrabold text-[#10172a]">Manual Financial Records</p>
                    {[
                      ["Monthly Allowance", "Income · Monthly", "+₦35,000", "USER_REPORTED"],
                      ["Campus Transport", "Expense · Weekly", "-₦3,200", "ESTIMATED"],
                      ["Faculty Lab Dues", "Commitment · One-off", "-₦12,000", "USER_REPORTED"],
                    ].map(([name, kind, amt, tag]) => (
                      <div
                        key={name}
                        className="flex items-center justify-between rounded-xl border border-[#e2e5ef] bg-white p-3"
                      >
                        <div>
                          <p className="font-bold text-[#10172a]">{name}</p>
                          <p className="text-xs text-[#515a70]">{kind}</p>
                        </div>
                        <div className="text-right">
                          <p className="font-bold text-[#10172a]">{amt}</p>
                          <span className="text-[10px] font-bold uppercase text-[#4955c2]">{tag}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {active === "Savings" && (
                <div className="grid gap-4 md:grid-cols-2">
                  <SavingsGoalPreviewCard
                    name="Hostel Rent Renewal"
                    targetAmount={120000}
                    reportedAmount={45000}
                    confirmedAmount={25000}
                    targetDate="2027-06-01"
                    status="ACTIVE"
                  />
                  <SavingsGoalPreviewCard
                    name="Final Year Project Hardware"
                    targetAmount={60000}
                    reportedAmount={12000}
                    confirmedAmount={0}
                    targetDate="2027-04-20"
                    status="ACTIVE"
                  />
                </div>
              )}

              {active === "Opportunities" && (
                <div className="grid gap-4 md:grid-cols-2">
                  <OpportunityPreviewCard
                    title="OAU Research Assistant Stipend (Part-time)"
                    category="student_earning"
                    organiser="Faculty Tech Lab"
                    closesOn="2027-02-28"
                    verified={true}
                    feeAmount={null}
                  />
                  <OpportunityPreviewCard
                    title="Student Textbook Bulk Print Discount"
                    category="campus_deal"
                    organiser="Campus Press Co-op"
                    closesOn="2027-01-30"
                    verified={false}
                    feeAmount={2500}
                  />
                </div>
              )}

              {active === "Payments" && (
                <div className="grid gap-4 md:grid-cols-2">
                  <PaymentStatusPreviewCard
                    description="Contribution: Hostel Rent Renewal"
                    amount={10000}
                    reference="KBQ-7F9A21C8"
                    status="SUCCEEDED"
                    fulfilmentNote="Novac verified · Savings updated"
                  />
                  <PaymentStatusPreviewCard
                    description="Contribution: Laptop Repair Fund"
                    amount={5000}
                    reference="KBQ-3B19D04E"
                    status="PENDING"
                    fulfilmentNote="Awaiting server verification"
                  />
                </div>
              )}

              {active === "Activity" && (
                <div className="space-y-2.5">
                  {[
                    ["PAYMENT", "Novac verified checkout · KBQ-7F9A21C8", "+₦10,000", "SUCCEEDED"],
                    ["SAVINGS_CONTRIBUTION", "Reported contribution · Laptop Repair Fund", "₦6,000", "USER_REPORTED"],
                    ["FINANCIAL_COMMITMENT", "Confirmed Faculty & Lab Dues", "₦12,000", "USER_REPORTED"],
                    ["BALANCE_SNAPSHOT", "Recorded current balance", "₦28,500", "USER_REPORTED"],
                  ].map(([type, desc, amt, status]) => (
                    <div
                      key={desc}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#e2e5ef] bg-[#f6f7fb] p-3.5 text-sm"
                    >
                      <div>
                        <span className="text-[10px] font-bold uppercase tracking-wider text-[#4955c2]">{type}</span>
                        <p className="font-semibold text-[#10172a]">{desc}</p>
                      </div>
                      <div className="text-right">
                        <p className="font-extrabold text-[#10172a]">{amt}</p>
                        <p className="text-[11px] font-semibold text-[#087568]">{status}</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {active === "Connected Banking" && (
                <div className="grid gap-4 md:grid-cols-2">
                  <BankConnectionPreviewCard
                    institution="Guaranty Trust Bank"
                    maskedNumber="•••• 4821"
                    accountType="Savings"
                    availability="AVAILABLE"
                    lastSynced="4 mins ago"
                  />
                  <div className="rounded-2xl border border-[#e2e5ef] bg-[#f6f7fb] p-5 text-xs space-y-2.5">
                    <p className="font-heading text-sm font-extrabold text-[#10172a]">
                      Imported Bank Transactions (MONO)
                    </p>
                    <div className="flex items-center justify-between rounded-xl bg-white p-3 border border-[#e2e5ef]">
                      <span>NIP/TRF Allowance Credit</span>
                      <span className="font-bold text-[#087568]">+₦35,000</span>
                    </div>
                    <div className="flex items-center justify-between rounded-xl bg-white p-3 border border-[#e2e5ef]">
                      <span>POS / Campus Cafe</span>
                      <span className="font-bold text-[#10172a]">-₦1,650</span>
                    </div>
                    <p className="text-[11px] text-[#515a70]">
                      Kept distinct from your manual records so nothing is silently double-counted.
                    </p>
                  </div>
                </div>
              )}
            </motion.div>
          </div>
        </div>
      </section>
    </MotionConfig>
  );
}

