import { CheckCircle2, Clock, Landmark, ShieldCheck, Sparkles, Tag } from "lucide-react";
import { Ring } from "@/components/ring";
import { naira } from "@/lib/finance";

export function SavingsGoalPreviewCard({
  name,
  targetAmount,
  reportedAmount,
  confirmedAmount,
  targetDate,
  status = "ACTIVE",
}: {
  name: string;
  targetAmount: number;
  reportedAmount: number;
  confirmedAmount: number;
  targetDate: string;
  status?: string;
}) {
  return (
    <div className="rounded-2xl border border-[var(--line)] bg-[var(--paper)] p-5 shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3.5">
          <Ring value={reportedAmount + confirmedAmount} max={targetAmount} />
          <div>
            <p className="font-heading text-base font-extrabold text-[var(--ink)]">{name}</p>
            <p className="text-xs text-[var(--muted)]">Target {naira(targetAmount)} · Due {targetDate}</p>
          </div>
        </div>
        <span className="rounded-full bg-[var(--mint)] px-2.5 py-1 text-[11px] font-bold uppercase tracking-wide text-[var(--green)]">
          {status}
        </span>
      </div>
      <div className="mt-4 grid grid-cols-2 gap-2.5 rounded-xl bg-[var(--bg)] p-3 text-xs">
        <div>
          <p className="text-[var(--muted)]">You reported</p>
          <p className="mt-0.5 text-sm font-bold text-[var(--ink)]">{naira(reportedAmount)}</p>
        </div>
        <div>
          <p className="text-[var(--muted)]">Payment confirmed</p>
          <p className="mt-0.5 text-sm font-bold text-[var(--green)]">{naira(confirmedAmount)}</p>
        </div>
      </div>
    </div>
  );
}

export function AffordabilityPreviewCard({
  itemLabel,
  cost,
  verdict,
  lowestProjected,
  buffer,
  note,
}: {
  itemLabel: string;
  cost: number;
  verdict: "AFFORDABLE" | "TIGHT" | "NOT_AFFORDABLE" | "UNKNOWN";
  lowestProjected: number | null;
  buffer: number;
  note: string;
}) {
  const palette =
    verdict === "AFFORDABLE"
      ? "bg-[var(--mint)] text-[var(--green)]"
      : verdict === "TIGHT"
        ? "bg-amber-100 text-amber-900"
        : verdict === "NOT_AFFORDABLE"
          ? "bg-rose-100 text-rose-800"
          : "bg-slate-100 text-slate-700";

  return (
    <div className="rounded-2xl border border-[var(--line)] bg-[var(--paper)] p-5 shadow-sm">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--muted)]">30-Day Affordability Check</p>
          <p className="font-heading mt-0.5 text-base font-extrabold text-[var(--ink)]">
            {itemLabel} · {naira(cost)}
          </p>
        </div>
        <span className={`rounded-full px-3 py-1 text-xs font-bold ${palette}`}>{verdict.replace("_", " ")}</span>
      </div>
      <div className="mt-4 grid grid-cols-2 gap-3 text-xs">
        <div className="rounded-xl bg-[var(--bg)] p-3">
          <p className="text-[var(--muted)]">Lowest balance in 30d</p>
          <p className="mt-0.5 text-sm font-extrabold text-[var(--ink)]">
            {lowestProjected === null ? "Unknown" : naira(lowestProjected)}
          </p>
        </div>
        <div className="rounded-xl bg-[var(--bg)] p-3">
          <p className="text-[var(--muted)]">Minimum buffer</p>
          <p className="mt-0.5 text-sm font-extrabold text-[var(--ink)]">{naira(buffer)}</p>
        </div>
      </div>
      <p className="mt-3 text-xs leading-relaxed text-[var(--muted)]">{note}</p>
    </div>
  );
}

export function OpportunityPreviewCard({
  title,
  category,
  organiser,
  closesOn,
  verified,
  feeAmount,
}: {
  title: string;
  category: string;
  organiser: string;
  closesOn: string;
  verified: boolean;
  feeAmount?: number | null;
}) {
  return (
    <div className="rounded-2xl border border-[var(--line)] bg-[var(--paper)] p-5 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-[var(--soft)] px-2.5 py-1 text-[11px] font-bold text-[var(--brand)]">
          <Tag className="size-3" />
          {category.replace("_", " ")}
        </span>
        {verified ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-[var(--mint)] px-2.5 py-1 text-[11px] font-bold text-[var(--green)]">
            <ShieldCheck className="size-3" /> Organiser verified
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-600">
            Unverified listing
          </span>
        )}
      </div>
      <h4 className="font-heading mt-3 text-base font-extrabold text-[var(--ink)]">{title}</h4>
      <p className="mt-1 text-xs text-[var(--muted)]">
        By {organiser} · Closes {closesOn} · {feeAmount ? `Fee ${naira(feeAmount)}` : "Free to apply"}
      </p>
    </div>
  );
}

export function BankConnectionPreviewCard({
  institution,
  maskedNumber,
  accountType,
  availability,
  lastSynced,
}: {
  institution: string;
  maskedNumber: string;
  accountType: string;
  availability: "AVAILABLE" | "PROCESSING" | "PARTIAL";
  lastSynced: string;
}) {
  return (
    <div className="rounded-2xl border border-[var(--line)] bg-[var(--paper)] p-5 shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="grid size-10 place-items-center rounded-xl bg-[var(--soft)] text-[var(--brand)]">
            <Landmark className="size-5" />
          </div>
          <div>
            <p className="font-heading text-sm font-extrabold text-[var(--ink)]">{institution}</p>
            <p className="text-xs text-[var(--muted)]">
              {accountType} · {maskedNumber}
            </p>
          </div>
        </div>
        <span className="rounded-full bg-[var(--soft)] px-2.5 py-1 text-[11px] font-bold text-[var(--brand)]">
          MONO · Read-only
        </span>
      </div>
      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--line)] pt-3 text-xs">
        <span className="inline-flex items-center gap-1 font-semibold text-[var(--green)]">
          {availability === "AVAILABLE" ? <CheckCircle2 className="size-3.5" /> : <Clock className="size-3.5" />}
          Data: {availability}
        </span>
        <span className="text-[var(--muted)]">Synced {lastSynced}</span>
      </div>
    </div>
  );
}

export function PaymentStatusPreviewCard({
  description,
  amount,
  reference,
  status,
  fulfilmentNote,
}: {
  description: string;
  amount: number;
  reference: string;
  status: "PENDING" | "SUCCEEDED" | "FAILED";
  fulfilmentNote: string;
}) {
  const pill =
    status === "SUCCEEDED"
      ? "bg-[var(--mint)] text-[var(--green)]"
      : status === "PENDING"
        ? "bg-amber-100 text-amber-900"
        : "bg-rose-100 text-rose-800";

  return (
    <div className="rounded-2xl border border-[var(--line)] bg-[var(--paper)] p-5 shadow-sm">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="font-heading text-sm font-extrabold text-[var(--ink)]">{description}</p>
          <p className="text-xs text-[var(--muted)]">Ref {reference}</p>
        </div>
        <span className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${pill}`}>{status}</span>
      </div>
      <div className="mt-3 flex items-baseline justify-between">
        <span className="text-lg font-extrabold text-[var(--ink)]">{naira(amount)}</span>
        <span className="inline-flex items-center gap-1 text-xs text-[var(--muted)]">
          <Sparkles className="size-3.5 text-[var(--brand)]" />
          {fulfilmentNote}
        </span>
      </div>
    </div>
  );
}
