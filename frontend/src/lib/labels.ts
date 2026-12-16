import type { Tone } from "@/components/ui";

export const humanize = (s: string | null | undefined) =>
  !s ? "Unknown" : s.replaceAll("_", " ").toLowerCase().replace(/^\w/, (c) => c.toUpperCase());

export const verificationLabel = (s: string) =>
  ({ USER_REPORTED: "Reported by you", BANK_VERIFIED: "From connected bank", VERIFIED: "Verified" } as Record<string, string>)[s] ?? humanize(s);

export const frequencyLabel = (s: string) => ({ one_off: "One-off" } as Record<string, string>)[s] ?? humanize(s);

export const categoryLabel = (s: string) =>
  ({
    campus_deal: "Campus deal", affordable_service: "Affordable service", group_purchase: "Group purchase",
    student_earning: "Student earning", scholarship_grant: "Scholarship or grant", student_business: "Student business",
    verified_vendor: "Verified vendor",
  } as Record<string, string>)[s] ?? humanize(s);

/** Exactly what the backend tracks. It records one payment status and does not track service fulfilment. */
export function paymentStatus(status: string): { label: string; tone: Tone; detail: string } {
  switch (status) {
    case "CREATED": return { label: "Created", tone: "neutral", detail: "Order created. No payment has been made yet." };
    case "PENDING": return { label: "Pending", tone: "warn", detail: "Waiting for the payment provider to confirm." };
    case "SUCCEEDED": return { label: "Payment confirmed", tone: "ok", detail: "The provider confirmed the payment to KobIQ's server." };
    case "FAILED": return { label: "Failed", tone: "danger", detail: "The payment did not go through. If you see a debit, keep your reference and contact support before retrying." };
    case "UNKNOWN": return { label: "Needs attention", tone: "warn", detail: "KobIQ could not confirm the outcome. Check again shortly, and keep your reference if you contact support." };
    case "REVERSED": return { label: "Reversed", tone: "info", detail: "This payment was reversed." };
    case "REFUND_PENDING": return { label: "Refund pending", tone: "warn", detail: "A refund has started and has not completed." };
    case "REFUNDED": return { label: "Refunded", tone: "info", detail: "This payment was refunded." };
    default: return { label: humanize(status), tone: "neutral", detail: "" };
  }
}

export const dateLabel = (iso: string) => new Date(iso).toLocaleDateString("en-NG", { day: "numeric", month: "short", year: "numeric" });
export const dateTimeLabel = (iso: string) => new Date(iso).toLocaleString("en-NG", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
