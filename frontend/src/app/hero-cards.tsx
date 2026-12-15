"use client";
import { motion, MotionConfig } from "motion/react";
const cards = [
  ["Savings goal", "₦18,000 of ₦45,000", "Laptop repair, you reported this", "lg:ml-0"],
  ["Campus opportunity", "Closes in 6 days", "Check eligibility before applying", "lg:ml-20"],
  ["Payment", "Pending", "Waiting for KobIQ to confirm", "lg:ml-8"],
];
export function HeroCards() {
  return (
    <MotionConfig reducedMotion="user">
      <figure className="rounded-3xl bg-navy p-6 sm:p-10">
        <div className="relative space-y-4 border-l-2 border-teal/60 pl-6">
          {cards.map(([label, value, note, shift], i) => (
            <motion.div key={label} className={`relative max-w-xs rounded-2xl bg-white p-5 ${shift}`}
              initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} whileHover={{ y: -4 }}
              transition={{ delay: 0.15 * i, duration: 0.5 }}>
              <p className="text-sm text-ink">{label}</p>
              <p className="text-2xl font-extrabold">{value}</p>
              <p className="text-sm text-ink">{note}</p>
            </motion.div>
          ))}
        </div>
        <figcaption className="mt-6 text-sm text-white/70">Illustrative example, not real account data.</figcaption>
      </figure>
    </MotionConfig>
  );
}
