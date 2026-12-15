export const naira = (n: number) => "₦" + n.toLocaleString("en-NG");
/** null means an input is unknown; unknown is never treated as zero. */
export function leftAfter(available: number | null, cost: number | null, commitments: number[] | undefined) {
  if (available === null || cost === null || !commitments) return null;
  return available - cost - commitments.reduce((a, b) => a + b, 0);
}
