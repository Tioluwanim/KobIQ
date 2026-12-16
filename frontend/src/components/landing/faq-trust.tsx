import { ChevronDown, LockKeyhole, ShieldCheck, Eye } from "lucide-react";

const trust = [
  { icon: LockKeyhole, title: "Your bank password stays with your bank", body: "If you connect a bank, you sign in inside the connection provider's window. KobIQ never sees your password, PIN or OTP, and can't move your money." },
  { icon: Eye, title: "Figures you can trace", body: "KobIQ labels what you reported, what came from a connected bank and what is calculated. Unknown stays unknown; it is never shown as zero." },
  { icon: ShieldCheck, title: "Optional cookies are opt-in", body: "KobIQ asks before saving optional preferences and doesn't use analytics or advertising cookies today." },
];

const faqs = [
  { q: "Is KobIQ a bank or a wallet?", a: "No. KobIQ doesn't hold your money or operate a wallet, and you don't fund anything. It helps you understand your finances, protects your decisions and surfaces opportunities." },
  { q: "How do payments work?", a: "For payment features that are switched on, KobIQ creates an order and sends you to checkout with its payment partner, Novac. KobIQ then confirms the result with the provider on its server. Coming back from checkout is never treated as proof of payment. Not every payment type is available yet." },
  { q: "Do I have to connect my bank?", a: "No. Everything works with figures you enter yourself. A bank connection is optional, and you can disconnect it at any time." },
  { q: "Does KobIQ verify opportunities?", a: "Some organisers are marked as verified by KobIQ moderation; many are not. KobIQ doesn't check whether you qualify, so read the requirements and never pay to be considered for an opportunity you haven't checked." },
  { q: "Is the intelligence a trained AI model?", a: "Today the twin, forecasts and Guardian checks use fixed calculations on your records. KobIQ will say so if that changes." },
  { q: "Do I need a school email?", a: "No." },
];

export function FaqTrust() {
  return (
    <section id="trust" aria-labelledby="trust-title" className="bg-[#f6f7fb] px-5 py-20 sm:px-8">
      <div className="mx-auto max-w-5xl">
        <h2 id="trust-title" className="font-heading text-3xl font-extrabold tracking-tight text-[#10172a] sm:text-4xl">Built to be honest with you</h2>
        <div className="mt-8 grid gap-4 md:grid-cols-3">
          {trust.map((t) => (
            <div key={t.title} className="rounded-2xl border border-[#e2e5ef] bg-white p-5">
              <t.icon className="size-6 text-[#4955c2]" aria-hidden />
              <h3 className="mt-3 font-extrabold text-[#10172a]">{t.title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-[#515a70]">{t.body}</p>
            </div>
          ))}
        </div>

        <h2 id="faq" className="mt-16 font-heading text-2xl font-extrabold text-[#10172a] sm:text-3xl">Questions</h2>
        <div className="mt-5 divide-y divide-[#e2e5ef] rounded-2xl border border-[#e2e5ef] bg-white">
          {faqs.map((f) => (
            <details key={f.q} className="group p-5">
              <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-4 font-bold text-[#10172a] [&::-webkit-details-marker]:hidden">
                {f.q}
                <ChevronDown className="size-5 shrink-0 text-[#515a70] transition group-open:rotate-180 motion-reduce:transition-none" aria-hidden />
              </summary>
              <p className="mt-2 text-sm leading-relaxed text-[#515a70]">{f.a}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}
