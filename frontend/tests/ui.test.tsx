// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import axe from "axe-core";
import type { ReactNode } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { CookieBanner } from "../src/components/consent/cookie-banner";
import { Amount, BalanceToggle, BalanceVisibilityProvider, ToastProvider } from "../src/components/ui";
import { paymentStatus } from "../src/lib/labels";
import { reopenConsent, saveConsent } from "../src/lib/consent";
import { safeAppPath } from "../src/lib/safe-redirect";
import PayPage from "../src/app/app/pay/page";
import PlansPage from "../src/app/app/plans/page";

vi.mock("next/link", () => ({ default: ({ href, children, ...r }: { href: string; children: ReactNode }) => <a href={href} {...r}>{children}</a> }));

const wrap = (ui: ReactNode) => (
  <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
    <ToastProvider><BalanceVisibilityProvider>{ui}</BalanceVisibilityProvider></ToastProvider>
  </QueryClientProvider>
);
const stored = () => JSON.parse(localStorage.getItem("kobiq_consent") ?? "null");

beforeEach(() => { localStorage.clear(); act(() => reopenConsent()); });
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

// ---- consent
test("banner offers equal accept / reject / customise and stores nothing before a choice", () => {
  render(<CookieBanner />);
  const names = ["Reject optional", "Customise", "Accept all"];
  const buttons = names.map((n) => screen.getByRole("button", { name: n }));
  expect(new Set(buttons.map((b) => b.className)).size).toBe(1); // same visual weight
  expect(localStorage.getItem("kobiq_consent")).toBeNull();
});
test("reject optional stores functional=false and hides the banner", () => {
  render(<CookieBanner />);
  fireEvent.click(screen.getByRole("button", { name: "Reject optional" }));
  expect(stored()).toMatchObject({ functional: false, version: 1 });
  expect(screen.queryByRole("button", { name: "Accept all" })).toBeNull();
});
test("accept all stores functional=true; withdrawing consent deletes the hide-amounts preference", () => {
  render(<CookieBanner />);
  fireEvent.click(screen.getByRole("button", { name: "Accept all" }));
  expect(stored().functional).toBe(true);
  localStorage.setItem("kobiq_hide_amounts", "1");
  cleanup(); act(() => reopenConsent());
  render(<CookieBanner />);
  fireEvent.click(screen.getByRole("button", { name: "Reject optional" }));
  expect(localStorage.getItem("kobiq_hide_amounts")).toBeNull();
});
test("hide-amounts hides immediately but is only saved with functional consent", () => {
  const ui = wrap(<><BalanceToggle /><Amount value="5000" /></>);
  render(ui);
  fireEvent.click(screen.getByRole("button", { name: "Hide amounts" }));
  expect(screen.queryByText("₦5,000")).toBeNull();           // hidden for this page view
  expect(localStorage.getItem("kobiq_hide_amounts")).toBeNull(); // but not stored: no consent yet
  cleanup(); act(() => saveConsent(true));
  render(ui);
  fireEvent.click(screen.getByRole("button", { name: "Hide amounts" }));
  expect(localStorage.getItem("kobiq_hide_amounts")).toBe("1");
});

// ---- honesty of money and payment labels
test("missing amounts say Unknown, never zero", () => {
  render(wrap(<><Amount value={null} /><Amount value="" /></>));
  expect(screen.getAllByText("Unknown")).toHaveLength(2);
});
test("payment labels do not claim fulfilment", () => {
  expect(paymentStatus("SUCCEEDED").label).toBe("Payment confirmed");
  expect(paymentStatus("PENDING").tone).toBe("warn");
  expect(paymentStatus("UNKNOWN").label).toBe("Needs attention");
  for (const s of ["CREATED", "PENDING", "SUCCEEDED", "FAILED", "UNKNOWN", "REVERSED", "REFUND_PENDING", "REFUNDED"]) {
    expect(paymentStatus(s).detail.toLowerCase()).not.toContain("delivered");
  }
});
test("post-login redirect only accepts in-app paths", () => {
  expect(safeAppPath("/app/pay")).toBe("/app/pay");
  for (const bad of ["https://evil.example", "//evil.example", "/login", "javascript:alert(1)", "/app\\evil", null]) expect(safeAppPath(bad)).toBe("/app");
});

// ---- Pay flow against the real backend contract
function stubApi(redirect: string) {
  const calls: Array<{ url: string; method: string; body: unknown }> = [];
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    const method = init?.method ?? "GET"; const body = init?.body ? JSON.parse(String(init.body)) : undefined;
    calls.push({ url: String(url), method, body });
    const json = (d: unknown, status = 200) => new Response(JSON.stringify(d), { status });
    if (String(url).endsWith("/payments/capabilities")) return json({ checkout_configured: true, environment: "test" });
    if (String(url).endsWith("/payments") && method === "GET") return json({ items: [], total: 0, limit: 20, offset: 0 });
    if (String(url).endsWith("/payments") && method === "POST") return json({ id: "11111111-1111-4111-8111-111111111111", amount: "1500.00", currency: "NGN", description: "Hostel fee", status: "CREATED" }, 201);
    if (String(url).endsWith("/initiate")) return json({ order_id: "11111111-1111-4111-8111-111111111111", transaction_reference: "T1", redirect_url: redirect, status: "PENDING" });
    return json({}, 404);
  });
  return calls;
}
async function submitPayment() {
  fireEvent.change(await screen.findByLabelText("What is this for?"), { target: { value: "Hostel fee" } });
  fireEvent.change(screen.getByLabelText("Amount (NGN)"), { target: { value: "1500" } });
  fireEvent.click(screen.getByRole("button", { name: "Review and continue" }));
}
test("pay: creates with accepted fields only, initiates, and waits for the user's click before leaving", async () => {
  const calls = stubApi("https://checkout.example.com/pay/abc");
  render(wrap(<PayPage />));
  await submitPayment();
  const link = await screen.findByRole("link", { name: /Continue to checkout/ });
  expect(link.getAttribute("href")).toBe("https://checkout.example.com/pay/abc");
  expect(link.getAttribute("rel")).toContain("noopener");
  expect(screen.getByText("checkout.example.com")).toBeDefined();
  const create = calls.find((c) => c.method === "POST" && c.url.endsWith("/payments"))!;
  expect(Object.keys(create.body as object).sort()).toEqual(["amount", "description", "order_type"]);
  expect(calls.some((c) => c.url.endsWith("/11111111-1111-4111-8111-111111111111/initiate") && c.method === "POST")).toBe(true);
  expect(calls.some((c) => c.url.includes("/checkout"))).toBe(false);
});
test("pay: refuses a non-https checkout link", async () => {
  stubApi("http://insecure.example.com/pay");
  render(wrap(<PayPage />));
  await submitPayment();
  await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("unusable checkout link"));
  expect(screen.queryByRole("link", { name: /Continue to checkout/ })).toBeNull();
});

// ---- accessibility (structure only: jsdom can't compute colour contrast; see contrast table in docs)
async function violations(container: HTMLElement) {
  const r = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  return r.violations.map((v) => `${v.id}: ${v.nodes[0]?.html.slice(0, 80)}`);
}
test("axe: cookie banner and customise sheet have no structural violations", async () => {
  const { container } = render(<CookieBanner />);
  expect(await violations(container)).toEqual([]);
});
test("axe: pay page has no structural violations", async () => {
  stubApi("https://checkout.example.com/x");
  const { container } = render(wrap(<PayPage />));
  await screen.findByText("No payments yet");
  expect(await violations(container)).toEqual([]);
});

// ---- Savings: body must match the backend's PlanCreate (found by running against the real backend: extra fields were rejected with 422)
test("savings: create sends only fields the backend accepts", async () => {
  const calls: Array<{ url: string; method: string; body: Record<string, unknown> | undefined }> = [];
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    const method = init?.method ?? "GET";
    calls.push({ url: String(url), method, body: init?.body ? JSON.parse(String(init.body)) : undefined });
    return new Response(JSON.stringify(method === "GET" ? { items: [], total: 0 } : {}), { status: method === "POST" ? 201 : 200 });
  });
  render(wrap(<PlansPage />));
  fireEvent.change(await screen.findByLabelText("Goal name"), { target: { value: "Laptop" } });
  fireEvent.change(screen.getByLabelText("Target amount (NGN)"), { target: { value: "100000" } });
  fireEvent.change(screen.getByLabelText("Target date"), { target: { value: "2027-06-30" } });
  fireEvent.change(screen.getByLabelText("Amount you plan to save (optional)"), { target: { value: "10000" } });
  fireEvent.click(screen.getByRole("button", { name: "Create goal" }));
  await waitFor(() => expect(calls.some((c) => c.method === "POST")).toBe(true));
  const post = calls.find((c) => c.method === "POST")!;
  expect(Object.keys(post.body!).sort()).toEqual(["cadence", "name", "planned_amount", "target_amount", "target_date"]);
});

import PaymentComplete from '../src/app/app/payments/complete/page';
import BanksPage from '../src/app/app/banks/page';
vi.mock('next/navigation', () => ({
  useSearchParams: () => new URLSearchParams('reference=abc&status=SUCCEEDED'),
}));

const order = { id: 'order', amount: '1500', description: 'Fees', customer_reference: 'internal', updated_at: '2026-01-01' };
test('redirect status never overrides the server verification result', async () => {
  const fetcher = vi.fn(async (url: string) => Response.json({
    ...order, provider_reference: 'abc', status: url.endsWith('/verify') ? 'FAILED' : 'PENDING',
  }));
  vi.stubGlobal('fetch', fetcher);
  render(wrap(<PaymentComplete />));
  await screen.findByText('Failed');
  expect(screen.queryByText('Payment confirmed')).toBeNull();
  expect(fetcher).toHaveBeenCalledWith(expect.stringContaining('/payments/order/verify'), expect.objectContaining({method: 'POST'}));
});

test('orders without checkout references display without calling verification', async () => {
  const fetcher = vi.fn(async () => Response.json({...order, status: 'CREATED', provider_reference: null}));
  vi.stubGlobal('fetch', fetcher);
  render(wrap(<PaymentComplete />));
  await screen.findByText('Created');
  expect(fetcher).toHaveBeenCalledTimes(1);
});

test('Mono close after callback cannot mask a failed completion', async () => {
  vi.stubGlobal('MonoConnect', class {
    constructor(private options: {onSuccess: (r: {code: string}) => void; onClose: () => void}) {}
    setup() {}
    open() { this.options.onSuccess({code: 'test'}); this.options.onClose(); }
  });
  vi.stubGlobal('fetch', async (url: string) => {
    if (url.endsWith('/start')) return Response.json({connection_id: 'test', widget_enabled: true, public_key: 'test'});
    if (url.endsWith('/complete')) return Response.json({detail: 'Provider unavailable'}, {status: 503});
    return Response.json([]);
  });
  render(wrap(<BanksPage />));
  fireEvent.click(screen.getByRole('checkbox'));
  fireEvent.click(screen.getByRole('button', {name: 'Connect a bank'}));
  await screen.findByText(/Connection not confirmed/);
  expect(screen.queryByText(/Bank connected\./)).toBeNull();
});

import { Receiving } from '../src/app/app/pay/receiving';
import Opportunities from '../src/app/app/opportunities/page';
import Twin from '../src/app/app/twin/page';
import Guardian from '../src/app/app/protect/page';

test('unsupported receiving bank responses do not enable account creation', async () => {
  vi.stubGlobal('fetch', async (url: string) => Response.json(url.endsWith('/receiving/account') ? {enabled:true,account:null} : {items: [{}]}));
  render(wrap(<Receiving />));
  await screen.findByText('No supported receiving banks available.');
  expect(screen.queryByText('Request account')).toBeNull();
});
test('recommendations unwrap ranked opportunities and link to the real listing', async () => {
  vi.stubGlobal('fetch', async (url: string) => Response.json({items: url.endsWith('recommendations') ? [{opportunity: {id:'grant', title:'Study grant',category:'scholarship_grant',is_open:true}}] : []}));
  render(wrap(<Opportunities />));
  fireEvent.click(screen.getByText('Recommended'));
  expect((await screen.findByText('Study grant')).closest('a')?.getAttribute('href')).toBe('/app/opportunities/grant');
});
test('Twin explains missing financial data', async () => {
  vi.stubGlobal('fetch', async () => Response.json({ data_quality: {has_any_data: false}, items: [] }));
  render(wrap(<Twin />));
  await screen.findByText('Nothing to model yet');
});
test('Guardian presents a high risk assessment for review, not as fraud', async () => {
  vi.stubGlobal('fetch', async () => Response.json({items:[{id:'a',classification:'HIGH_RISK',assessed_at:'2026-01-01',result:{suggested_next_step:'Review this debit'}}]}));
  render(wrap(<Guardian />));
  await screen.findByText('Unusual activity');
  expect(screen.getByText(/Review this debit/)).toBeDefined();
});
test('completed plans retain history but cannot accept new savings', async () => {
  vi.stubGlobal('fetch', async () => Response.json({items:[{id:'p', status:'COMPLETED', name:'Rent', target_amount:'100',target_date:'2026-01-01',progress:{percent_recorded:'100',total_recorded:'100',remaining:'0',payment_confirmed:'0',days_left:0}}]}));
  render(wrap(<PlansPage />));
  await screen.findByText('Contribution history');
  expect(screen.queryByText('Record saving')).toBeNull();
});
