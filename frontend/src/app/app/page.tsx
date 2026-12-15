"use client";

import { QueryClient, QueryClientProvider, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useMemo, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { signOut } from "@/lib/auth/auth-service";
import { naira } from "@/lib/finance";

type Page<T> = { items: T[]; total: number; limit: number; offset: number };
type Me = { first_name: string; last_name: string; email: string; phone_number?: string; institution?: string | null; study_level?: string | null; financial_aim?: string | null };
type Plan = { id: string; name: string; status: string; target_amount: string; target_date: string; progress: { total_recorded: string; payment_confirmed: string; remaining: string; percent_recorded: string } };
type Opportunity = { id: string; title: string; category: string; eligibility: string; closes_on: string | null; organiser_verified: boolean };
type Activity = { event_id: string; event_type: string; description: string; amount: string | null; status: string; timestamp: string };
type FinanceRecord = { id: string; kind: "income"|"expense"|"commitment"; name: string; category: string; amount: string; currency: string; frequency: string; start_date: string; end_date: string | null; source: string; verification_status: string; confirmed_at: string };
type Balance = { amount: string; as_of: string; source: string; verification_status: string } | null;
type Preferences = { minimum_buffer: string | null; declared_none: Array<"income"|"expense"|"commitment"> };
type Summary = { month: string; summary: { income: { amount: string|null }; expenses: { amount: string|null }; commitments: { amount: string|null }; net: string|null; available_to_save: string|null; missing: string[] }; spending_by_category: Array<{ category: string; amount: string; percent: string }> };
type Upcoming = { total: string | null; items: Array<{ due: string; name: string; category: string; amount: string; estimated: boolean; outdated: boolean }> };
type Affordability = { verdict: string; checked_until: string; lowest_balance: string | null; lowest_on: string | null; buffer: string | null; missing: string[]; warnings: string[] };
type BankAccount = { id: string; institution_name: string | null; account_name: string | null; account_number_masked: string | null; account_type: string | null; currency: string; balance_available: string | null; data_status: string };
type BankConnection = { id: string; provider: string; status: string; data_status: string; consent_status: string; institution_name: string | null; provider_account_id: string | null; last_sync_at: string | null; accounts: BankAccount[] };
type BankTx = { id: string; provider_transaction_id: string; amount: string; currency: string; direction: string; narration: string | null; transaction_at: string; category: string | null; source: string };
type Payment = { id: string; status: string; amount: string; currency: string; description: string; provider_reference: string | null; customer_reference: string };
type Checkout = { order_id: string; provider: string; provider_reference: string; checkout_url: string; amount: string; currency: string; expires_at: string };
type Twin = { generated_at: string; financial_state: { balance: { amount: string; as_of: string } | null; monthly_summary: { net: string | null; missing: string[] } }; uncertainty: { confidence: { overall: string; records: string; balance: string }; missing_inputs: string[] }; data_quality: { has_any_data: boolean; bank_connected?: boolean }; provenance?: { sources_used?: Array<{ source_id: string; kind: string; used?: boolean; reason?: string | null }> } };
type Guardian = { decision: string; reasons: string[]; missing_information: string[]; warnings: string[]; projected: { lowest_balance: string | null; lowest_on: string | null; buffer: string | null } };
type Simulation = { name: string; baseline: { monthly_projection: { net: string | null; available_to_save: string | null } }; simulated: { monthly_projection: { net: string | null; available_to_save: string | null } }; comparison: { monthly_net_delta: string | null; monthly_available_to_save_delta: string | null; verdict_changed: boolean }; assumptions: string[]; notes: string[] };

const client = new QueryClient();
const tabs = ["Home", "Plans", "Discover", "Insights", "Activity", "Profile"] as const;

function money(v: string | number | null | undefined) {
  if (v === null || v === undefined || v === "") return "Unknown";
  const n = Number(v);
  return Number.isFinite(n) ? naira(n) : String(v);
}

function Shell() {
  const [tab, setTab] = useState<(typeof tabs)[number]>("Home");
  const [wide, setWide] = useState(true);
  const [q, setQ] = useState("");
  const [afford, setAfford] = useState<Affordability | null>(null);
  const [affordError, setAffordError] = useState("");
  const [bankMessage, setBankMessage] = useState("");
  const [monoCode, setMonoCode] = useState("");
  const [activeConn, setActiveConn] = useState("");
  const [simResult, setSimResult] = useState<Simulation | null>(null);
  const [simError, setSimError] = useState("");
  const qc = useQueryClient();

  const me = useQuery({ queryKey: ["me"], queryFn: () => api<Me>("/users/me") });
  const plans = useQuery({ queryKey: ["plans"], queryFn: () => api<Page<Plan>>("/savings/plans"), enabled: !!me.data });
  const opps = useQuery({ queryKey: ["opportunities", q], queryFn: () => api<Page<Opportunity>>(`/opportunities?q=${encodeURIComponent(q)}`), enabled: !!me.data });
  const activity = useQuery({ queryKey: ["activity"], queryFn: () => api<Page<Activity>>("/activity"), enabled: !!me.data });
  const records = useQuery({ queryKey: ["records"], queryFn: () => api<Page<FinanceRecord>>("/finance/records"), enabled: !!me.data });
  const balance = useQuery({ queryKey: ["balance"], queryFn: () => api<Balance>("/finance/balance"), enabled: !!me.data });
  const prefs = useQuery({ queryKey: ["preferences"], queryFn: () => api<Preferences>("/finance/preferences"), enabled: !!me.data });
  const summary = useQuery({ queryKey: ["summary"], queryFn: () => api<Summary>("/finance/summary"), enabled: !!me.data });
  const upcoming = useQuery({ queryKey: ["upcoming"], queryFn: () => api<Upcoming>("/finance/upcoming"), enabled: !!me.data });
  const twin = useQuery({ queryKey: ["twin"], queryFn: () => api<Twin>("/intelligence/twin"), enabled: !!me.data });
  const banks = useQuery({ queryKey: ["banks"], queryFn: () => api<BankConnection[]>("/bank-connections"), enabled: !!me.data });
  const bankTx = useQuery({ queryKey: ["bank-tx", activeConn], queryFn: () => api<BankTx[]>(`/bank-connections/${activeConn}/transactions`), enabled: !!me.data && !!activeConn });

  const mutation = useMutation({
    mutationFn: async (input: { path: string; method?: "POST" | "PATCH" | "PUT" | "DELETE"; body?: unknown; headers?: Record<string,string> }) =>
      api(input.path, { method: input.method ?? "POST", body: input.body, headers: input.headers }),
    onSuccess: () => {
      void Promise.all([
        qc.invalidateQueries({ queryKey: ["plans"] }),
        qc.invalidateQueries({ queryKey: ["records"] }),
        qc.invalidateQueries({ queryKey: ["balance"] }),
        qc.invalidateQueries({ queryKey: ["preferences"] }),
        qc.invalidateQueries({ queryKey: ["summary"] }),
        qc.invalidateQueries({ queryKey: ["upcoming"] }),
        qc.invalidateQueries({ queryKey: ["banks"] }),
        qc.invalidateQueries({ queryKey: ["bank-tx"] }),
        qc.invalidateQueries({ queryKey: ["activity"] }),
      ]);
    },
  });

  const monthNet = summary.data?.summary.net ?? null;
  const nextCommitment = upcoming.data?.items?.[0];
  const primaryConn = activeConn || banks.data?.[0]?.id || "";

  if (me.isPending) return <main className="p-8"><div className="mx-auto max-w-4xl animate-pulse rounded-3xl bg-slate-100 p-10">Loading your account...</div></main>;
  if (me.isError || !me.data) return <main className="p-8">Please <Link className="underline" href="/login">sign in</Link>.</main>;

  async function createPlan(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await api("/savings/plans", { target_amount: form.get("target_amount"), target_date: form.get("target_date"), name: form.get("name"), category: "other", frequency: "monthly", amount_per_interval: form.get("amount_per_interval") || undefined, preferred_day: "last" });
    (event.target as HTMLFormElement).reset();
    void qc.invalidateQueries({ queryKey: ["plans"] });
  }

  async function addRecord(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await api("/finance/records", { kind: form.get("kind"), name: form.get("name"), category: form.get("category"), amount: form.get("amount"), frequency: form.get("frequency"), start_date: form.get("start_date"), verification_status: "USER_REPORTED" });
    (event.target as HTMLFormElement).reset();
    void Promise.all([qc.invalidateQueries({ queryKey: ["records"] }), qc.invalidateQueries({ queryKey: ["summary"] }), qc.invalidateQueries({ queryKey: ["upcoming"] })]);
  }

  async function saveBalance(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await api("/finance/balance", { amount: form.get("amount"), as_of: form.get("as_of") || undefined, verification_status: "USER_REPORTED" });
    (event.target as HTMLFormElement).reset();
    void Promise.all([qc.invalidateQueries({ queryKey: ["balance"] }), qc.invalidateQueries({ queryKey: ["summary"] })]);
  }

  async function savePrefs(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const declared = ["income","expense","commitment"].filter((k) => form.get(`none_${k}`) === "on");
    const buffer = String(form.get("minimum_buffer") || "").trim();
    await api("/finance/preferences", { method: "PUT", body: { minimum_buffer: buffer || null, declared_none: declared } });
    void Promise.all([qc.invalidateQueries({ queryKey: ["preferences"] }), qc.invalidateQueries({ queryKey: ["summary"] }), qc.invalidateQueries({ queryKey: ["upcoming"] })]);
  }

  async function checkAffordability(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAffordError("");
    const form = new FormData(event.currentTarget);
    try {
      const body = { amount: form.get("amount"), purchase_date: form.get("purchase_date") || undefined };
      // Prefer existing intelligence Guardian endpoint; fall back to finance affordability endpoint.
      try {
        const g = await api<Guardian>("/intelligence/guardian/assess", { method: "POST", body });
        setAfford({ verdict: g.decision, checked_until: "", lowest_balance: g.projected?.lowest_balance ?? null, lowest_on: g.projected?.lowest_on ?? null, buffer: g.projected?.buffer ?? null, missing: g.missing_information || [], warnings: g.warnings || [] });
      } catch {
        const result = await api<Affordability>("/finance/affordability", { method: "POST", body });
        setAfford(result);
      }
    } catch (e) { setAffordError((e as Error).message); }
  }

  async function startPayment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const order = await api<Payment>("/payments", { method: "POST", body: { order_type: "ONE_TIME", amount: form.get("amount"), currency: "NGN", customer_reference: form.get("customer_reference"), description: form.get("description") }, headers: { "Idempotency-Key": crypto.randomUUID() } });
    const checkout = await api<Checkout>(`/payments/${order.id}/checkout`, { method: "POST", body: { email: me.data?.email, first_name: me.data?.first_name, last_name: me.data?.last_name, phone_number: me.data?.phone_number || "+2348000000000" } });
    window.location.assign(checkout.checkout_url);
  }

  async function connectBank() {
    setBankMessage("");
    try {
      const start = await api<{ connection_id: string; widget_enabled: boolean; public_key: string | null; message: string }>("/bank-connections/start", { method: "POST", body: { consent_accepted: true, consent_version: "v1" } });
      setActiveConn(start.connection_id);
      if (!start.widget_enabled || !start.public_key) { setBankMessage(start.message + " Bank connection is not configured in this environment. You can continue using manual finance."); return; }
      const w = window as any;
      if (!w.MonoConnect) {
        await new Promise<void>((resolve, reject) => { const s = document.createElement("script"); s.src = "https://connect.mono.co/connect.js"; s.onload = () => resolve(); s.onerror = () => reject(new Error("Could not load Mono Connect")); document.body.appendChild(s); });
      }
      const connect = new (window as any).MonoConnect({ key: start.public_key, onSuccess: async ({ code }: { code: string }) => { await api(`/bank-connections/complete`, { method: "POST", body: { connection_id: start.connection_id, code } }); setBankMessage("Bank connected. Syncing may take a moment."); void qc.invalidateQueries({ queryKey: ["banks"] }); }, onClose: () => setBankMessage("Bank connection was not completed.") });
      connect.setup();
      connect.open();
    } catch (e) { setBankMessage((e as Error).message); }
  }

  async function completeBankManually() {
    if (!primaryConn || !monoCode) return;
    setBankMessage("");
    try { await api("/bank-connections/complete", { method: "POST", body: { connection_id: primaryConn, code: monoCode } }); setMonoCode(""); setBankMessage("Bank connection completed."); void qc.invalidateQueries({ queryKey: ["banks"] }); }
    catch (e) { setBankMessage((e as Error).message); }
  }

  const card = "rounded-2xl border border-[#e2e5ef] bg-white p-4 shadow-sm";
  const label = "text-xs font-bold uppercase tracking-wider text-[#515a70]";
  return (
    <div className={`min-h-screen bg-[#f7f7fb] pb-28 md:pb-0 ${wide ? "md:pl-56" : "md:pl-24"}`}>
      <nav className="fixed inset-x-0 bottom-0 z-20 grid grid-cols-3 gap-1 bg-[#10172a] p-2 text-white md:inset-y-0 md:right-auto md:flex md:w-56 md:flex-col md:p-3">
        <button className="hidden min-h-11 rounded-lg px-3 text-left text-sm md:block" aria-expanded={wide} onClick={() => setWide(!wide)}>{wide ? "Collapse menu" : "Expand"}</button>
        {tabs.map((item) => (
          <button key={item} aria-current={tab === item} onClick={() => setTab(item)} className="min-h-11 rounded-lg px-3 text-sm aria-[current=true]:bg-[#4955c2]">{item}</button>
        ))}
      </nav>

      <main className="mx-auto max-w-6xl space-y-4 px-4 py-6">
        <header className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className={label}>KobIQ dashboard</p>
            <h1 className="text-3xl font-extrabold text-[#10172a]">{tab === "Home" ? `Welcome, ${me.data.first_name}` : tab}</h1>
            <p className="text-sm text-[#515a70]">Manual finance works without bank linking. Connected banks are optional.</p>
          </div>
          <div className="text-sm text-[#515a70]">{me.data.email}</div>
        </header>

        {tab === "Home" && (
          <>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <div className={card}><p className={label}>Balance (reported)</p><p className="mt-2 text-2xl font-extrabold">{balance.data ? money(balance.data.amount) : "Not set"}</p><p className="mt-1 text-xs text-[#515a70]">{balance.data ? `As of ${balance.data.as_of} • ${balance.data.verification_status}` : "Add a balance in Insights."}</p></div>
              <div className={card}><p className={label}>This month net</p><p className="mt-2 text-2xl font-extrabold">{money(monthNet)}</p><p className="mt-1 text-xs text-[#515a70]">{summary.data?.summary.missing.length ? `Missing: ${summary.data.summary.missing.join(", ")}` : "Based on your records."}</p></div>
              <div className={card}><p className={label}>Next commitment</p><p className="mt-2 text-lg font-extrabold">{nextCommitment ? nextCommitment.name : "None upcoming"}</p><p className="mt-1 text-xs text-[#515a70]">{nextCommitment ? `${money(nextCommitment.amount)} on ${nextCommitment.due}` : "No upcoming commitments found."}</p></div>
              <div className={card}><p className={label}>Intelligence / bank</p><p className="mt-2 text-lg font-extrabold">{twin.data?.uncertainty?.confidence?.overall ? `Confidence: ${twin.data.uncertainty.confidence.overall}` : (banks.data?.find(b=>b.status==="CONNECTED") ? "Connected" : "Optional")}</p><p className="mt-1 text-xs text-[#515a70]">{banks.data?.find(b=>b.status==="CONNECTED")?.institution_name || (twin.data?.data_quality?.has_any_data ? "Twin is using available manual/platform data." : "Add records or connect a bank (optional).")}</p></div>
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              <form onSubmit={checkAffordability} className={card}>
                <h2 className="font-extrabold">Affordability check</h2>
                <p className="mt-1 text-sm text-[#515a70]">Simulation only. No money moves. Uses your saved records.</p>
                <div className="mt-3 grid gap-2 sm:grid-cols-2">
                  <input name="amount" type="number" min="1" step="0.01" required aria-label="Amount" placeholder="Amount (NGN)" className="field" />
                  <input name="purchase_date" type="date" aria-label="Purchase date" className="field" />
                </div>
                <button className="btn btn-main mt-3">Check affordability</button>
                {affordError ? <p role="alert" className="mt-3 text-sm text-red-700">{affordError}</p> : null}
                {afford ? <div className="mt-3 rounded-xl bg-[#f7f7fb] p-3 text-sm"><p className="font-bold">Verdict: {afford.verdict}</p><p>Lowest projected balance: {money(afford.lowest_balance)} {afford.lowest_on ? `on ${afford.lowest_on}` : ""}</p>{afford.missing.length ? <p className="text-amber-700">Missing: {afford.missing.join(", ")}</p> : null}{afford.warnings.length ? <p className="text-amber-700">Warnings: {afford.warnings.join(", ")}</p> : null}</div> : null}
              </form>

              <form onSubmit={startPayment} className={card}>
                <h2 className="font-extrabold">Make a Novac payment</h2>
                <p className="mt-1 text-sm text-[#515a70]">Creates a KobIQ payment order and redirects to Novac checkout. Confirmation happens server-side.</p>
                <div className="mt-3 grid gap-2">
                  <input name="description" required aria-label="Description" placeholder="What is this payment for?" className="field" />
                  <input name="customer_reference" required aria-label="Reference" placeholder="Your reference (e.g. plan name)" className="field" />
                  <input name="amount" type="number" min="1" step="0.01" required aria-label="Amount" placeholder="Amount (NGN)" className="field" />
                </div>
                <button className="btn btn-alt mt-3">Continue to Novac</button>
              </form>
            </div>
          </>
        )}

        {tab === "Plans" && (
          <>
            <form onSubmit={createPlan} className={`${card} grid gap-2 sm:grid-cols-2`}>
              <h2 className="font-extrabold sm:col-span-2">Create a savings plan</h2>
              <input name="name" required aria-label="Plan name" placeholder="Plan name" className="field" />
              <input name="target_amount" type="number" min="1" step="0.01" required aria-label="Target amount" placeholder="Target amount" className="field" />
              <input name="target_date" type="date" required aria-label="Target date" className="field" />
              <input name="amount_per_interval" type="number" min="1" step="0.01" aria-label="Monthly amount" placeholder="Monthly amount (optional)" className="field" />
              <button className="btn btn-main sm:col-span-2">Create plan</button>
            </form>
            {plans.isPending ? <div className="h-24 animate-pulse rounded-2xl bg-slate-200" /> : plans.data?.items.length ? plans.data.items.map((plan) => (
              <div key={plan.id} className={card}>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="font-extrabold">{plan.name}</p>
                    <p className="text-sm text-[#515a70]">Target {money(plan.target_amount)} by {plan.target_date}</p>
                  </div>
                  <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold">{plan.status}</span>
                </div>
                <div className="mt-3 h-2 rounded-full bg-slate-100"><div className="h-2 rounded-full bg-[#4955c2]" style={{ width: `${Math.min(Number(plan.progress.percent_recorded), 100)}%` }} /></div>
                <p className="mt-2 text-sm text-[#515a70]">{money(plan.progress.total_recorded)} recorded ({plan.progress.percent_recorded}%). Remaining {money(plan.progress.remaining)}.</p>
                <form className="mt-3 flex flex-wrap gap-2" onSubmit={async (event) => {
                  event.preventDefault();
                  const amount = new FormData(event.currentTarget).get("amount");
                  await api(`/savings/plans/${plan.id}/contributions`, { method: "POST", body: { amount }, headers: { "Idempotency-Key": crypto.randomUUID() } });
                  (event.currentTarget as HTMLFormElement).reset();
                  void qc.invalidateQueries({ queryKey: ["plans"] });
                }}>
                  <input name="amount" type="number" min="1" step="0.01" required aria-label="Contribution amount" placeholder="Amount you saved" className="field max-w-xs" />
                  <button className="btn btn-alt">Record saving</button>
                </form>
              </div>
            )) : <p className={`${card} text-sm text-[#515a70]`}>No savings plans yet. Create one to track progress.</p>}
          </>
        )}

        {tab === "Discover" && (
          <>
            <input aria-label="Search opportunities" placeholder="Search opportunities" value={q} onChange={(event) => setQ(event.target.value)} className="field" />
            {opps.isPending ? <div className="h-24 animate-pulse rounded-2xl bg-slate-200" /> : opps.data?.items.length ? opps.data.items.map((opportunity) => (
              <Link key={opportunity.id} href={`/app/opportunities/${opportunity.id}`} className={`${card} block`}>
                <p className="font-extrabold">{opportunity.title}</p>
                <p className="mt-1 text-sm text-[#515a70]">{opportunity.category.replaceAll("_", " ")} • {opportunity.organiser_verified ? "Organiser verified" : "Verification pending"}</p>
                {opportunity.closes_on && <p className="mt-1 text-sm">Closes {opportunity.closes_on}</p>}
              </Link>
            )) : <p className="rounded-2xl border border-dashed p-5 text-sm text-[#515a70]">No published opportunities match this search.</p>}
          </>
        )}

        {tab === "Insights" && (
          <>
            <div className="grid gap-4 lg:grid-cols-2">
              <form onSubmit={saveBalance} className={card}>
                <h2 className="font-extrabold">Balance snapshot</h2>
                <p className="mt-1 text-sm text-[#515a70]">Manual balance is supported. Latest snapshot is used by affordability checks.</p>
                <div className="mt-3 grid gap-2 sm:grid-cols-2">
                  <input name="amount" type="number" min="0" step="0.01" required aria-label="Balance amount" placeholder="Current balance" className="field" />
                  <input name="as_of" type="date" aria-label="Balance date" className="field" />
                </div>
                <button className="btn btn-main mt-3">Save balance</button>
                {balance.data ? <p className="mt-3 text-sm text-[#515a70]">Current: {money(balance.data.amount)} as of {balance.data.as_of} ({balance.data.verification_status}).</p> : <p className="mt-3 text-sm text-[#515a70]">No balance recorded yet.</p>}
              </form>

              <form onSubmit={savePrefs} className={card}>
                <h2 className="font-extrabold">Preferences</h2>
                <p className="mt-1 text-sm text-[#515a70]">Set a safety buffer and mark categories you genuinely have none of (not “unknown”).</p>
                <input name="minimum_buffer" type="number" min="0" step="0.01" defaultValue={prefs.data?.minimum_buffer ?? ""} aria-label="Minimum buffer" placeholder="Minimum buffer (NGN)" className="field mt-3" />
                <div className="mt-3 flex flex-wrap gap-3 text-sm">
                  {(["income","expense","commitment"] as const).map((k) => (
                    <label key={k} className="flex items-center gap-2"><input type="checkbox" name={`none_${k}`} defaultChecked={prefs.data?.declared_none?.includes(k) || false} /> I have no {k}</label>
                  ))}
                </div>
                <button className="btn btn-alt mt-3">Save preferences</button>
              </form>
            </div>

            <form onSubmit={addRecord} className={`${card} grid gap-2 sm:grid-cols-2`}>
              <h2 className="font-extrabold sm:col-span-2">Add financial record</h2>
              <select name="kind" aria-label="Record type" className="field" required>
                <option value="income">Income</option><option value="expense">Expense</option><option value="commitment">Commitment</option>
              </select>
              <input name="name" required aria-label="Name" placeholder="Name" className="field" />
              <input name="category" required pattern="[A-Za-z][A-Za-z _-]{0,31}" aria-label="Category" placeholder="Category" className="field" />
              <input name="amount" type="number" min="0.01" step="0.01" required aria-label="Amount" placeholder="Amount" className="field" />
              <select name="frequency" aria-label="Frequency" className="field" required>
                <option value="one_off">One-off</option><option value="daily">Daily</option><option value="weekly">Weekly</option><option value="monthly">Monthly</option><option value="yearly">Yearly</option>
              </select>
              <input name="start_date" type="date" required aria-label="Start date" className="field" />
              <button className="btn btn-main sm:col-span-2">Save record</button>
            </form>

            <form onSubmit={async (e)=>{e.preventDefault(); setSimError(""); const f=new FormData(e.currentTarget); const amount=String(f.get("amount")||"").trim(); const name=String(f.get("name")||"Simulation"); try { const res = await api<Simulation>("/intelligence/simulation/run", {method:"POST", body:{ name, horizon_days:30, changes: amount ? [{type:"one_off_expense", name, amount, date: new Date().toISOString().slice(0,10)}] : [] }}); setSimResult(res);} catch(err){ setSimError((err as Error).message);} }} className={card}>
              <h2 className="font-extrabold">Simulation (no real changes)</h2>
              <p className="mt-1 text-sm text-[#515a70]">Runs the existing deterministic simulation engine on an in-memory copy of your records.</p>
              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                <input name="name" aria-label="Simulation name" placeholder="Scenario name" className="field" defaultValue="One-off expense impact" />
                <input name="amount" type="number" min="1" step="0.01" aria-label="One-off expense amount" placeholder="One-off expense amount (optional)" className="field" />
              </div>
              <button className="btn btn-alt mt-3">Run simulation</button>
              {simError ? <p role="alert" className="mt-3 text-sm text-red-700">{simError}</p> : null}
              {simResult ? <div className="mt-3 rounded-xl bg-[#f7f7fb] p-3 text-sm"><p className="font-bold">{simResult.name}</p><p>Baseline net: {money(simResult.baseline.monthly_projection.net)} → Simulated net: {money(simResult.simulated.monthly_projection.net)}</p><p>Net delta: {money(simResult.comparison.monthly_net_delta)}</p><p className="text-[#515a70]">No real records were modified.</p></div> : null}
            </form>

            <div className={card}>
              <h2 className="font-extrabold">Summary</h2>
              <p className="mt-1 text-sm text-[#515a70]">Deterministic summary from your records. Missing data stays unknown.</p>
              <div className="mt-3 grid gap-3 sm:grid-cols-4 text-sm">
                <div><p className={label}>Income</p><p className="font-bold">{money(summary.data?.summary.income.amount)}</p></div>
                <div><p className={label}>Expenses</p><p className="font-bold">{money(summary.data?.summary.expenses.amount)}</p></div>
                <div><p className={label}>Commitments</p><p className="font-bold">{money(summary.data?.summary.commitments.amount)}</p></div>
                <div><p className={label}>Net</p><p className="font-bold">{money(summary.data?.summary.net)}</p></div>
              </div>
              {summary.data?.summary.missing?.length ? <p className="mt-3 text-sm text-amber-700">Missing inputs: {summary.data.summary.missing.join(", ")}</p> : null}
            </div>

            <div className="grid gap-3">
              {records.isPending ? <div className="h-24 animate-pulse rounded-2xl bg-slate-200" /> : records.data?.items.length ? records.data.items.map((record) => (
                <div key={record.id} className={card}>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-extrabold">{record.name}</p>
                      <p className="text-sm text-[#515a70]">{record.kind} • {record.category} • {record.frequency}</p>
                      <p className="mt-1 text-xs text-[#515a70]">Source: {record.source} • {record.verification_status} • confirmed {new Date(record.confirmed_at).toLocaleDateString()}</p>
                    </div>
                    <p className="font-extrabold">{money(record.amount)}</p>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <button className="btn btn-alt" onClick={() => mutation.mutate({ path: `/finance/records/${record.id}/confirm`, method: "POST" })}>Confirm still accurate</button>
                    <button className="btn btn-alt" onClick={() => { const amount = window.prompt("New amount (NGN)", record.amount); if (!amount) return; mutation.mutate({ path: `/finance/records/${record.id}`, method: "PATCH", body: { amount } }); }}>Edit amount</button>
                    <button className="btn btn-alt" onClick={() => { if (window.confirm("Delete this record?")) mutation.mutate({ path: `/finance/records/${record.id}`, method: "DELETE" }); }}>Delete</button>
                  </div>
                </div>
              )) : <p className={`${card} text-sm text-[#515a70]`}>No financial records yet. Add income/expenses/commitments to power summaries and affordability checks.</p>}
            </div>
          </>
        )}

        {tab === "Activity" && (
          <>
            <div className={card}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="font-extrabold">Connected banks (optional)</h2>
                  <p className="mt-1 text-sm text-[#515a70]">Consent-based Mono connection. KobIQ never asks for bank PIN/password/OTP. Manual finance still works if you skip this.</p>
                </div>
                <div className="flex gap-2">
                  <button className="btn btn-main" onClick={() => void connectBank()}>Connect bank</button>
                  {primaryConn ? <button className="btn btn-alt" onClick={() => mutation.mutate({ path: `/bank-connections/${primaryConn}/sync`, method: "POST" })}>Sync</button> : null}
                </div>
              </div>
              {bankMessage ? <p className="mt-3 text-sm text-[#515a70]">{bankMessage}</p> : null}
              {primaryConn ? (
                <div className="mt-3 flex flex-wrap gap-2">
                  <input value={monoCode} onChange={(e)=>setMonoCode(e.target.value)} aria-label="Mono code" placeholder="Mono code (manual fallback)" className="field max-w-xs" />
                  <button className="btn btn-alt" onClick={() => void completeBankManually()}>Complete with code</button>
                </div>
              ) : null}
              <div className="mt-4 space-y-3">
                {banks.isPending ? <div className="h-20 animate-pulse rounded-xl bg-slate-100" /> : banks.data?.length ? banks.data.map((conn) => (
                  <div key={conn.id} className="rounded-xl border border-[#e2e5ef] p-3">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <p className="font-bold">{conn.institution_name || "Bank connection"}</p>
                        <p className="text-xs text-[#515a70]">Status: {conn.status} • Data: {conn.data_status} • Consent: {conn.consent_status}</p>
                        <p className="text-xs text-[#515a70]">Last sync: {conn.last_sync_at || "never"}</p>
                      </div>
                      <div className="flex gap-2">
                        <button className="btn btn-alt" onClick={() => { setActiveConn(conn.id); void qc.invalidateQueries({queryKey:["bank-tx", conn.id]}); }}>View transactions</button>
                        <button className="btn btn-alt" onClick={() => mutation.mutate({ path: `/bank-connections/${conn.id}/disconnect`, method: "POST" })}>Disconnect</button>
                      </div>
                    </div>
                    {conn.accounts?.length ? <div className="mt-2 text-sm text-[#515a70]">{conn.accounts.map(a => <div key={a.id}>{a.account_name || "Account"} {a.account_number_masked || ""} {a.balance_available ? `• Balance ${money(a.balance_available)}` : "• Balance unavailable"}</div>)}</div> : <p className="mt-2 text-sm text-[#515a70]">No account details available yet.</p>}
                  </div>
                )) : <p className="text-sm text-[#515a70]">No bank connected. This is fine — manual finance works.</p>}
              </div>
              {activeConn ? (
                <div className="mt-4">
                  <h3 className="font-bold">Recent bank transactions</h3>
                  {bankTx.isPending ? <p className="text-sm text-[#515a70] mt-2">Loading transactions...</p> : bankTx.data?.length ? (
                    <div className="mt-2 space-y-2">{bankTx.data.slice(0,10).map(tx => (
                      <div key={tx.id} className="flex items-center justify-between gap-3 rounded-lg bg-[#f7f7fb] px-3 py-2 text-sm">
                        <div><p className="font-medium">{tx.narration || "Transaction"}</p><p className="text-xs text-[#515a70]">{new Date(tx.transaction_at).toLocaleString()} • {tx.source}</p></div>
                        <p className={tx.direction === "CREDIT" ? "font-bold text-green-700" : "font-bold text-[#10172a]"}>{tx.direction === "CREDIT" ? "+" : "-"}{money(tx.amount)}</p>
                      </div>
                    ))}</div>
                  ) : <p className="mt-2 text-sm text-[#515a70]">No transactions synced yet.</p>}
                </div>
              ) : null}
            </div>

            <div className={card}>
              <h2 className="font-extrabold">Recent activity</h2>
              <div className="mt-3 space-y-3">
                {activity.isPending ? <div className="h-24 animate-pulse rounded-2xl bg-slate-200" /> : activity.data?.items.length ? activity.data.items.map((item) => (
                  <div key={item.event_id} className="rounded-xl bg-[#f7f7fb] p-3">
                    <p className="text-xs text-[#515a70]">{item.event_type.replaceAll("_", " ")}</p>
                    <p className="font-semibold">{item.description}</p>
                    <div className="mt-1 flex flex-wrap gap-3 text-sm text-[#515a70]"><span>{new Date(item.timestamp).toLocaleString()}</span><span>{item.status}</span>{item.amount ? <span>{money(item.amount)}</span> : null}</div>
                  </div>
                )) : <p className="text-sm text-[#515a70]">No account activity yet.</p>}
              </div>
            </div>
          </>
        )}

        {tab === "Profile" && (
          <div className={card}>
            <p className="font-extrabold text-lg">{me.data.first_name} {me.data.last_name}</p>
            <p className="text-sm text-[#515a70]">{me.data.email}</p>
            <div className="mt-3 grid gap-2 text-sm text-[#515a70] sm:grid-cols-2">
              <p><span className="font-semibold text-[#10172a]">Institution:</span> {me.data.institution || "Not set"}</p>
              <p><span className="font-semibold text-[#10172a]">Study level:</span> {me.data.study_level || "Not set"}</p>
              <p className="sm:col-span-2"><span className="font-semibold text-[#10172a]">Financial aim:</span> {me.data.financial_aim || "Not set"}</p>
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              <Link href="/onboarding" className="btn btn-alt">Edit student details</Link>
              <button className="btn btn-alt" onClick={() => signOut().finally(() => { window.location.assign("/login"); })}>Sign out</button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default function App() {
  return <QueryClientProvider client={client}><Shell /></QueryClientProvider>;
}
