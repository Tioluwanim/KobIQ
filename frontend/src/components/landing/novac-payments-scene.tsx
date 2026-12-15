import Link from "next/link";
import {
  ArrowRight,
  CheckCircle2,
  Clock3,
  CreditCard,
  FileText,
  ShieldCheck,
} from "lucide-react";

const PAYMENT_STEPS = [
  {
    number: "01",
    title: "KobIQ creates a payment order",
    description:
      "Your amount and payment reference are recorded first, so the transaction has an identity that can be checked later.",
    Icon: FileText,
  },
  {
    number: "02",
    title: "You complete checkout with Novac",
    description:
      "KobIQ sends you to Novac's hosted checkout. Payment details are handled on the provider checkout page, not stored in a KobIQ wallet.",
    Icon: CreditCard,
  },
  {
    number: "03",
    title: "KobIQ verifies before confirming",
    description:
      "The backend checks the provider reference, order reference, NGN currency and amount with Novac. A redirect alone is not proof of payment.",
    Icon: ShieldCheck,
  },
];

const PAYMENT_ASSURANCES = [
  "A payment reference is tied to the order.",
  "The backend verifies payment details with the provider.",
  "An incomplete or unverified payment is not shown as successful.",
];

export function NovacPaymentsScene() {
  return (
    <section
      id="novac-payments"
      aria-labelledby="novac-payments-title"
      className="border-t border-[#e2e5ef] bg-[#10172a] px-5 py-20 text-white sm:px-8 lg:py-28"
    >
      <div className="mx-auto max-w-6xl">
        <div className="grid items-start gap-12 lg:grid-cols-[0.9fr_1.1fr] lg:gap-16">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full border border-[#83e2d1]/25 bg-[#153e3d]/70 px-3.5 py-2 text-xs font-bold tracking-wide text-[#a8eee2]">
              <CreditCard className="size-4" aria-hidden="true" />
              PAYMENT INFRASTRUCTURE · NOVAC
            </span>

            <h2
              id="novac-payments-title"
              className="font-heading mt-5 text-3xl font-extrabold leading-tight tracking-tight sm:text-4xl lg:text-5xl"
            >
              Payments through Novac. Confirmation by KobIQ.
            </h2>

            <p className="mt-5 text-base leading-relaxed text-[#bec6dc] sm:text-lg">
              When you make a payment in KobIQ, the flow starts with a recorded
              order and continues on Novac&apos;s hosted checkout. KobIQ then
              verifies the payment with Novac on the server before treating it
              as successful.
            </p>

            <div className="mt-7 rounded-2xl border border-[#83e2d1]/20 bg-[#153e3d]/50 p-4">
              <div className="flex items-start gap-3">
                <ShieldCheck
                  className="mt-0.5 size-5 shrink-0 text-[#83e2d1]"
                  aria-hidden="true"
                />
                <div>
                  <p className="font-bold text-white">
                    No KobIQ wallet. No customer deposits.
                  </p>
                  <p className="mt-1 text-sm leading-relaxed text-[#bec6dc]">
                    KobIQ is not a bank and does not hold customer deposits.
                    Payment status is based on server-side verification, not
                    just the checkout redirect.
                  </p>
                </div>
              </div>
            </div>

            <Link href="/register" className="btn btn-brand mt-7 inline-flex px-6">
              Get started with KobIQ
              <ArrowRight className="size-4" aria-hidden="true" />
            </Link>
          </div>

          <div className="space-y-4">
            {PAYMENT_STEPS.map(({ number, title, description, Icon }) => (
              <article
                key={number}
                className="rounded-2xl border border-[#354059] bg-[#192238] p-5 sm:p-6"
              >
                <div className="flex items-start gap-4">
                  <div className="grid size-11 shrink-0 place-items-center rounded-xl bg-[#29335e] text-[#aeb6ff]">
                    <Icon className="size-5" aria-hidden="true" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-[11px] font-extrabold tracking-[0.16em] text-[#83e2d1]">
                      STEP {number}
                    </p>
                    <h3 className="font-heading mt-1 text-lg font-extrabold text-white">
                      {title}
                    </h3>
                    <p className="mt-2 text-sm leading-relaxed text-[#bec6dc]">
                      {description}
                    </p>
                  </div>
                </div>
              </article>
            ))}

            <div className="rounded-2xl border border-[#354059] bg-[#192238] p-5 sm:p-6">
              <div className="flex items-center gap-2">
                <CheckCircle2
                  className="size-5 text-[#83e2d1]"
                  aria-hidden="true"
                />
                <h3 className="font-heading font-extrabold text-white">
                  Designed around payment clarity
                </h3>
              </div>
              <ul className="mt-4 space-y-3">
                {PAYMENT_ASSURANCES.map((assurance) => (
                  <li
                    key={assurance}
                    className="flex items-start gap-2.5 text-sm leading-relaxed text-[#bec6dc]"
                  >
                    <CheckCircle2
                      className="mt-0.5 size-4 shrink-0 text-[#83e2d1]"
                      aria-hidden="true"
                    />
                    <span>{assurance}</span>
                  </li>
                ))}
              </ul>
            </div>

            <p className="flex items-start gap-2 rounded-xl bg-[#121b30] px-4 py-3 text-xs leading-relaxed text-[#aeb8ce]">
              <Clock3 className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
              Payment and bill-payment options may vary while provider services
              are being tested and enabled. The app will show the services
              currently available to your account.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
