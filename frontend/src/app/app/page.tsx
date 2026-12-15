"use client";

import { QueryClient, QueryClientProvider, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { signOut } from "@/lib/auth/auth-service";
import { naira } from "@/lib/finance";

type Page<T> = { items: T[]; total: number; limit: number; offset: number };
type Me = {
  first_name: string;
  last_name: string;
  email: string;
  institution?: string | null;
  study_level?: string | null;
  financial_aim?: string | null;
};
type Plan = {
  id: string;
  name: string;
  status: string;
  target_amount: string;
  target_date: string;
  progress: {
    total_recorded: string;
    payment_confirmed: string;
    remaining: string;
    percent_recorded: string;
  };
};
type Opportunity = {
  id: string;
  title: string;
  category: string;
  eligibility: string;
  closes_on: string | null;
  fee_amount: string | null;
  organiser_verified: boolean;
};
type Activity = {
  event_id: string;
  event_type: string;
  description: string;
  amount: string | null;
  status: string;
  timestamp: string;
};
type FinanceRecord = {
  id: string;
  kind: string;
  name: string;
  category: string;
  amount: string;
  frequency: string;
  start_date: string;
};
type Twin = { financial_state?: { net?: string; available_to_save?: string } };

const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
const tabs = ["Home", "Discover", "Grow", "Insights", "Activity", "Profile"] as const;
const card = "rounded-2xl border border-slate-200 bg-white p-5";

function Shell() {
  const [tab, setTab] = useState<(typeof tabs)[number]>("Home");
  const [wide, setWide] = useState(true);
  const [q, setQ] = useState("");
  const qc = useQueryClient();

  const me = useQuery({ queryKey: ["me"], queryFn: () => api<Me>("/users/me") });
  const plans = useQuery({
    queryKey: ["plans"],
    queryFn: () => api<Page<Plan>>("/savings/plans?limit=50"),
  });
  const opps = useQuery({
    queryKey: ["opportunities", q],
    queryFn: () => api<Page<Opportunity>>(`/opportunities?q=${encodeURIComponent(q)}&limit=50`),
  });
  const records = useQuery({
    queryKey: ["finance-records"],
    queryFn: () => api<Page<FinanceRecord>>("/finance/records?limit=50"),
  });
  const activity = useQuery({
    queryKey: ["activity"],
    queryFn: () => api<Page<Activity>>("/activity?limit=50"),
  });
  const twin = useQuery({
    queryKey: ["twin"],
    queryFn: () => api<Twin>("/intelligence/twin"),
  });

  const mutation = useMutation({
    mutationFn: (input: {
      path: string;
      method?: "POST" | "PATCH" | "PUT" | "DELETE";
      body?: unknown;
      headers?: Record<string, string>;
    }) => api(input.path, { method: input.method, body: input.body, headers: input.headers }),
    onSuccess: () => { void qc.invalidateQueries(); },
  });

  if (me.isPending) {
    return <main className="min-h-screen p-8"><p className="animate-pulse text-slate-500">Loading your KobIQ…</p></main>;
  }
  if (me.isError) {
    return <main className="min-h-screen p-8"><p role="alert">{me.error.message} <Link className="underline" href="/login">Sign in</Link></p></main>;
  }

  const planItems = plans.data?.items ?? [];

  function addPlan(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    mutation.mutate({
      path: "/savings/plans",
      method: "POST",
      body: {
        name: form.get("name"),
        target_amount: form.get("target_amount"),
        target_date: form.get("target_date"),
      },
    });
  }

  function addRecord(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    mutation.mutate({
      path: "/finance/records",
      method: "POST",
      body: {
        kind: form.get("kind"),
        name: form.get("name"),
        category: form.get("category"),
        amount: form.get("amount"),
        frequency: form.get("frequency"),
        start_date: form.get("start_date"),
        verification_status: "USER_REPORTED",
      },
    });
  }

  return (
    <div className={`min-h-screen bg-mist pb-28 md:pb-0 ${wide ? "md:pl-48" : "md:pl-24"}`}>
      <nav className={`fixed inset-x-0 bottom-0 z-20 grid grid-cols-3 gap-1 bg-navy p-2 text-white md:inset-y-0 md:right-auto md:flex md:w-48 md:flex-col`}>
        <button className="hidden min-h-11 md:block" aria-expanded={wide} onClick={() => setWide(!wide)}>
          {wide ? "Collapse" : "Expand"}
        </button>
        {tabs.map((item) => (
          <button
            key={item}
            aria-current={tab === item}
            onClick={() => setTab(item)}
            className="min-h-11 rounded-lg px-3 text-sm aria-[current=true]:bg-violet"
          >
            {item}
          </button>
        ))}
      </nav>

      <main className="mx-auto max-w-4xl space-y-4 p-5">
        <h1 className="text-2xl font-extrabold">
          {tab === "Home" ? `Hello, ${me.data.first_name}` : tab}
        </h1>
        {mutation.isError && <p role="alert" className="rounded-xl bg-red-50 p-3 text-red-700">{mutation.error.message}</p>}

        {tab === "Home" && (
          <>
            {twin.isPending ? (
              <div className="h-32 animate-pulse rounded-3xl bg-slate-200" />
            ) : (
              <div className="grid gap-3 rounded-3xl bg-navy p-6 text-white sm:grid-cols-2">
                <div>
                  <p className="text-sm text-white/70">Estimated net</p>
                  <p className="text-3xl font-extrabold">{twin.data?.financial_state?.net ? naira(Number(twin.data.financial_state.net)) : "Unknown"}</p>
                </div>
                <div>
                  <p className="text-sm text-white/70">Available to save</p>
                  <p className="text-3xl font-extrabold">{twin.data?.financial_state?.available_to_save ? naira(Number(twin.data.financial_state.available_to_save)) : "Unknown"}</p>
                </div>
              </div>
            )}
            {plans.isPending ? <div className="h-24 animate-pulse rounded-2xl bg-slate-200" /> :
              planItems.length ? planItems.map((plan) => (
                <div key={plan.id} className={card}>
                  <p className="font-extrabold">{plan.name}</p>
                  <p className="mt-1 text-sm text-ink">{naira(Number(plan.progress.total_recorded))} of {naira(Number(plan.target_amount))} recorded · {plan.progress.remaining} remaining</p>
                </div>
              )) : <p className="rounded-2xl border border-dashed p-5 text-sm text-ink">No savings plans yet. Create one in Grow.</p>}
          </>
        )}

        {tab === "Grow" && (
          <>
            <form onSubmit={addPlan} className={`${card} grid gap-2`}>
              <h2 className="font-extrabold">Create a savings plan</h2>
              <input name="name" required minLength={2} aria-label="Goal name" placeholder="Goal name" className="field" />
              <input name="target_amount" type="number" min="1" step="0.01" required aria-label="Target amount" placeholder="Target amount" className="field" />
              <input name="target_date" type="date" required aria-label="Target date" className="field" />
              <button disabled={mutation.isPending} className="btn btn-main">{mutation.isPending ? "Saving…" : "Create goal"}</button>
            </form>
            {plans.isPending ? <div className="h-24 animate-pulse rounded-2xl bg-slate-200" /> :
              planItems.map((plan) => (
                <div key={plan.id} className={card}>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-extrabold">{plan.name}</p>
                      <p className="text-sm text-ink">Target {naira(Number(plan.target_amount))} by {plan.target_date}</p>
                    </div>
                    <button
                      className="btn btn-alt"
                      onClick={() => mutation.mutate({
                        path: `/savings/plans/${plan.id}/${plan.status === "PAUSED" ? "resume" : "pause"}`,
                        method: "POST",
                        body: {},
                      })}
                    >
                      {plan.status === "PAUSED" ? "Resume" : "Pause"}
                    </button>
                  </div>
                  <form className="mt-3 flex gap-2" onSubmit={(event) => {
                    event.preventDefault();
                    const amount = new FormData(event.currentTarget).get("amount");
                    mutation.mutate({
                      path: `/savings/plans/${plan.id}/contributions`,
                      method: "POST",
                      body: { amount },
                      headers: { "Idempotency-Key": crypto.randomUUID() },
                    });
                    event.currentTarget.reset();
                  }}>
                    <input name="amount" type="number" min="1" step="0.01" required aria-label="Contribution amount" placeholder="Amount you reported" className="field" />
                    <button disabled={mutation.isPending} className="btn btn-alt">Record saving</button>
                  </form>
                </div>
              ))}
          </>
        )}

        {tab === "Discover" && (
          <>
            <input aria-label="Search opportunities" placeholder="Search opportunities" value={q} onChange={(event) => setQ(event.target.value)} className="field" />
            {opps.isPending ? <div className="h-24 animate-pulse rounded-2xl bg-slate-200" /> :
              opps.data?.items.length ? opps.data.items.map((opportunity) => (
                <Link key={opportunity.id} href={`/app/opportunities/${opportunity.id}`} className={`${card} block`}>
                  <p className="font-extrabold">{opportunity.title}</p>
                  <p className="mt-1 text-sm text-ink">{opportunity.category} · {opportunity.organiser_verified ? "Organiser verified" : "Verification pending"}</p>
                  {opportunity.closes_on && <p className="mt-1 text-sm">Closes {opportunity.closes_on}</p>}
                </Link>
              )) : <p className="rounded-2xl border border-dashed p-5 text-sm text-ink">No published opportunities match this search.</p>}
          </>
        )}

        {tab === "Insights" && (
          <>
            <form onSubmit={addRecord} className={`${card} grid gap-2 sm:grid-cols-2`}>
              <h2 className="font-extrabold sm:col-span-2">Add financial information</h2>
              <select name="kind" aria-label="Record type" className="field" required>
                <option value="income">Income</option>
                <option value="expense">Expense</option>
                <option value="commitment">Commitment</option>
              </select>
              <input name="name" required aria-label="Name" placeholder="Name" className="field" />
              <input name="category" required pattern="[A-Za-z][A-Za-z _-]{0,31}" aria-label="Category" placeholder="Category" className="field" />
              <input name="amount" type="number" min="0.01" step="0.01" required aria-label="Amount" placeholder="Amount" className="field" />
              <select name="frequency" aria-label="Frequency" className="field" required>
                <option value="one_off">One-off</option>
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
                <option value="monthly">Monthly</option>
                <option value="yearly">Yearly</option>
              </select>
              <input name="start_date" type="date" required aria-label="Start date" className="field" />
              <button disabled={mutation.isPending} className="btn btn-main sm:col-span-2">{mutation.isPending ? "Saving…" : "Save record"}</button>
            </form>
            {records.isPending ? <div className="h-24 animate-pulse rounded-2xl bg-slate-200" /> :
              records.data?.items.map((record) => (
                <div key={record.id} className={card}>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-extrabold">{record.name}</p>
                      <p className="text-sm text-ink">{record.kind} · {record.category} · {record.frequency}</p>
                    </div>
                    <p className="font-extrabold">{naira(Number(record.amount))}</p>
                  </div>
                </div>
              ))}
          </>
        )}

        {tab === "Activity" && (
          activity.isPending ? <div className="h-24 animate-pulse rounded-2xl bg-slate-200" /> :
            activity.data?.items.length ? activity.data.items.map((item) => (
              <div key={item.event_id} className={card}>
                <p className="text-sm text-ink">{item.event_type.replaceAll("_", " ")}</p>
                <p className="font-extrabold">{item.description}</p>
                {item.amount && <p>{naira(Number(item.amount))}</p>}
                <p className="text-sm">{item.status}</p>
              </div>
            )) : <p className="rounded-2xl border border-dashed p-5 text-sm text-ink">No account activity yet.</p>
        )}

        {tab === "Profile" && (
          <div className={card}>
            <p className="font-extrabold">{me.data.first_name} {me.data.last_name}</p>
            <p className="text-sm text-ink">{me.data.email}</p>
            {me.data.institution && <p className="mt-2 text-sm">{me.data.institution} · {me.data.study_level}</p>}
            <Link href="/onboarding" className="btn btn-alt mt-4 inline-block">Edit student details</Link>
            <button className="btn btn-alt ml-2 mt-4" onClick={() => signOut().finally(() => location.assign("/login"))}>Sign out</button>
          </div>
        )}
      </main>
    </div>
  );
}

export default function App() {
  return <QueryClientProvider client={client}><Shell /></QueryClientProvider>;
}
