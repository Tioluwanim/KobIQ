"use client";

import { useEffect, useRef } from "react";
import Image from "next/image";
import Link from "next/link";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { MotionConfig, motion } from "motion/react";
import { ArrowDown, ArrowRight, CalendarClock, Receipt, Sparkles, TrendingUp, Wallet, Zap } from "lucide-react";
import iconMark from "../../../app/icon.png";
import logoWordmark from "../../../../public/brand/logo.png";

type RealityNode = {
  id: string;
  label: string;
  amount: string;
  meta: string;
  tone: "inflow" | "expense" | "commitment" | "unexpected" | "opportunity";
  desktopPos: string;
  chaosOffset: { x: number; y: number; r: number; scale: number };
};

const REALITY_NODES: RealityNode[] = [
  {
    id: "allowance",
    label: "Monthly Allowance",
    amount: "+₦35,000",
    meta: "Arrived Mon · Irregular cadence",
    tone: "inflow",
    desktopPos: "lg:left-[4%] lg:top-[16%]",
    chaosOffset: { x: -70, y: -45, r: -8, scale: 1.04 },
  },
  {
    id: "food-transport",
    label: "Food & Campus Transport",
    amount: "-₦4,800",
    meta: "3 days · Daily drift",
    tone: "expense",
    desktopPos: "lg:right-[6%] lg:top-[14%]",
    chaosOffset: { x: 85, y: -35, r: 9, scale: 0.98 },
  },
  {
    id: "airtime-data",
    label: "Airtime & Mobile Data",
    amount: "-₦3,500",
    meta: "15 GB bundle · Expiring soon",
    tone: "expense",
    desktopPos: "lg:left-[2%] lg:top-[48%]",
    chaosOffset: { x: -95, y: 20, r: -11, scale: 0.95 },
  },
  {
    id: "school-dues",
    label: "Faculty & Lab Dues",
    amount: "₦12,000",
    meta: "Due Friday · Non-negotiable",
    tone: "commitment",
    desktopPos: "lg:right-[4%] lg:top-[45%]",
    chaosOffset: { x: 90, y: 25, r: 10, scale: 1.03 },
  },
  {
    id: "electricity",
    label: "Hostel Electricity Split",
    amount: "-₦2,800",
    meta: "Meter unit · Shared room",
    tone: "commitment",
    desktopPos: "lg:left-[12%] lg:bottom-[10%]",
    chaosOffset: { x: -60, y: 55, r: 7, scale: 0.96 },
  },
  {
    id: "unexpected",
    label: "Unexpected Laptop Repair",
    amount: "-₦16,500",
    meta: "Urgent · Unplanned cost",
    tone: "unexpected",
    desktopPos: "lg:right-[14%] lg:bottom-[12%]",
    chaosOffset: { x: 75, y: 60, r: -12, scale: 1.05 },
  },
  {
    id: "opportunity",
    label: "Campus Stipend Gig",
    amount: "+₦15,000",
    meta: "Closes in 4 days · Easy to miss",
    tone: "opportunity",
    desktopPos: "lg:left-[38%] lg:bottom-[4%]",
    chaosOffset: { x: 15, y: 80, r: 6, scale: 0.94 },
  },
];

function toneStyle(tone: RealityNode["tone"]) {
  switch (tone) {
    case "inflow":
      return "border-[#83e2d1]/40 bg-[#153e3d]/85 text-[#f0f2ff]";
    case "commitment":
      return "border-[#aeb6ff]/40 bg-[#29335e]/85 text-[#f0f2ff]";
    case "unexpected":
      return "border-rose-400/45 bg-rose-950/75 text-rose-50";
    case "opportunity":
      return "border-amber-300/40 bg-[#192238]/90 text-[#f0f2ff]";
    default:
      return "border-white/15 bg-[#192238]/85 text-[#f0f2ff]";
  }
}

function ToneIcon({ tone }: { tone: RealityNode["tone"] }) {
  switch (tone) {
    case "inflow":
      return <Wallet className="size-4 text-[#83e2d1]" />;
    case "commitment":
      return <CalendarClock className="size-4 text-[#aeb6ff]" />;
    case "unexpected":
      return <Zap className="size-4 text-rose-300" />;
    case "opportunity":
      return <TrendingUp className="size-4 text-amber-300" />;
    default:
      return <Receipt className="size-4 text-[#bec6dc]" />;
  }
}

export function CinematicOpening() {
  const stageRef = useRef<HTMLDivElement>(null);
  const problemRef = useRef<HTMLElement>(null);
  const transformRef = useRef<HTMLElement>(null);

  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);
    const mm = gsap.matchMedia();

    mm.add("(min-width: 1024px) and (prefers-reduced-motion: no-preference)", () => {
      const cards = gsap.utils.toArray<HTMLElement>(".reality-node");

      // Scene 2: Fragmentation scrub as user scrolls through #the-problem
      const problemTl = gsap.timeline({
        scrollTrigger: {
          trigger: problemRef.current,
          start: "top 75%",
          end: "bottom 35%",
          scrub: 0.8,
        },
      });

      cards.forEach((card, idx) => {
        const cfg = REALITY_NODES[idx];
        problemTl.to(
          card,
          {
            x: cfg.chaosOffset.x,
            y: cfg.chaosOffset.y,
            rotation: cfg.chaosOffset.r,
            scale: cfg.chaosOffset.scale,
            duration: 1,
          },
          0
        );
      });

      problemTl.fromTo(
        ".problem-collision-badge",
        { opacity: 0, scale: 0.9, y: 18 },
        { opacity: 1, scale: 1, y: 0, duration: 0.6 },
        0.2
      );

      // Scene 3: Alignment & Transformation into KobIQ brand mark
      const transformTl = gsap.timeline({
        scrollTrigger: {
          trigger: transformRef.current,
          start: "top 80%",
          end: "center 45%",
          scrub: 0.7,
        },
      });

      transformTl
        .fromTo(
          ".transform-track",
          { opacity: 0, x: (i) => (i % 2 === 0 ? -48 : 48), y: 24 },
          { opacity: 1, x: 0, y: 0, stagger: 0.08, duration: 0.7 }
        )
        .fromTo(
          ".transform-brand-core",
          { opacity: 0, scale: 0.86, y: 24 },
          { opacity: 1, scale: 1, y: 0, duration: 0.8 },
          0.15
        );
    });

    return () => mm.revert();
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <div ref={stageRef} className="dark-theme bg-[#10172a] text-[#f0f2ff]">
        {/* SCENE 1 — THE REALITY */}
        <section
          aria-label="The student financial reality"
          className="relative flex min-h-[96vh] flex-col justify-center overflow-hidden px-5 pt-28 pb-16 sm:px-8"
        >
          {/* Subtle atmospheric radial lighting (no noisy particles) */}
          <div
            aria-hidden
            className="pointer-events-none absolute inset-0"
            style={{
              background:
                "radial-gradient(60% 50% at 50% 35%, rgba(73, 85, 194, 0.24) 0%, rgba(8, 117, 104, 0.10) 45%, rgba(16, 23, 42, 0) 100%)",
            }}
          />
          <div
            aria-hidden
            className="pointer-events-none absolute inset-0 opacity-20"
            style={{
              backgroundImage:
                "linear-gradient(to right, #354059 1px, transparent 1px), linear-gradient(to bottom, #354059 1px, transparent 1px)",
              backgroundSize: "72px 72px",
              maskImage: "radial-gradient(ellipse at center, black 35%, transparent 78%)",
            }}
          />

          <div className="relative mx-auto w-full max-w-7xl lg:min-h-[640px] lg:flex lg:items-center lg:justify-center">
            {/* Layered Floating Reality Nodes (Desktop positioned around center; stacked cleanly below on mobile/tablet) */}
            <div className="pointer-events-none hidden lg:block">
              {REALITY_NODES.map((node, i) => (
                <motion.div
                  key={node.id}
                  initial={{ opacity: 0, y: 24, scale: 0.96 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  transition={{ duration: 0.55, delay: 0.08 * i, ease: [0.22, 1, 0.36, 1] }}
                  className={`reality-node absolute z-10 w-60 rounded-2xl border p-3.5 backdrop-blur-md shadow-2xl ${toneStyle(
                    node.tone
                  )} ${node.desktopPos}`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-[#bec6dc]">
                      <ToneIcon tone={node.tone} />
                      {node.label}
                    </span>
                  </div>
                  <p className="font-heading mt-1.5 text-lg font-extrabold tracking-tight">{node.amount}</p>
                  <p className="mt-0.5 text-[11px] text-[#bec6dc]">{node.meta}</p>
                </motion.div>
              ))}
            </div>

            {/* Center Narrative */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}
              className="relative z-20 mx-auto max-w-2xl text-center"
            >
              <span className="inline-flex items-center gap-2 rounded-full border border-[#aeb6ff]/30 bg-[#29335e]/70 px-3.5 py-1.5 text-xs font-semibold tracking-wide text-[#aeb6ff]">
                <Sparkles className="size-3.5" />
                Built for student financial reality
              </span>
              <h1 className="font-heading mt-6 text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl lg:leading-[1.08]">
                Money comes in. Life happens. Are you ready for what comes next?
              </h1>
              <p className="mx-auto mt-5 max-w-xl text-base leading-relaxed text-[#bec6dc] sm:text-lg">
                An allowance lands on Monday. By Thursday it faces food, transport, airtime, mobile data,
                electricity, school dues, and the cost you didn’t see coming.
              </p>

              <div className="mt-8 flex flex-wrap items-center justify-center gap-3.5">
                <Link
                  href="/register"
                  className="btn btn-brand px-6 text-base shadow-lg shadow-[#4955c2]/35"
                >
                  Create free account
                  <ArrowRight className="size-4" />
                </Link>
                <a
                  href="#the-problem"
                  className="btn border border-white/20 bg-white/5 px-6 text-base text-white hover:bg-white/15"
                >
                  See the story
                  <ArrowDown className="size-4" />
                </a>
              </div>
              <p className="mt-4 text-xs text-[#bec6dc]/80">
                Illustrative student scenario · Manual entry always works · Optional bank connection
              </p>
            </motion.div>

            {/* Mobile & Tablet Clean Reality Grid */}
            <div className="mt-10 grid gap-3 sm:grid-cols-2 lg:hidden">
              {REALITY_NODES.slice(0, 6).map((node) => (
                <div
                  key={node.id}
                  className={`rounded-2xl border p-3.5 backdrop-blur-sm ${toneStyle(node.tone)}`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#bec6dc]">
                      <ToneIcon tone={node.tone} />
                      {node.label}
                    </span>
                    <span className="font-heading text-base font-extrabold">{node.amount}</span>
                  </div>
                  <p className="mt-1 text-xs text-[#bec6dc]">{node.meta}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* SCENE 2 — THE PROBLEM */}
        <section
          id="the-problem"
          ref={problemRef}
          className="relative border-t border-white/10 bg-[#0d1324] px-5 py-20 sm:px-8 lg:py-28"
        >
          <div className="mx-auto max-w-6xl">
            <div className="grid items-center gap-12 lg:grid-cols-12">
              <div className="lg:col-span-6">
                <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#aeb6ff]">02 · The Problem</p>
                <h2 className="font-heading mt-3 text-3xl font-extrabold tracking-tight text-white sm:text-4xl lg:text-5xl">
                  The problem isn’t always how much you have. It’s knowing what needs to happen next.
                </h2>
                <p className="mt-4 text-base leading-relaxed text-[#bec6dc]">
                  When balances sit in one place, deadlines sit in your head, and opportunities scroll past in group
                  chats, ordinary spending decisions feel like guesswork.
                </p>
              </div>

              <div className="lg:col-span-6">
                <div className="problem-collision-badge rounded-3xl border border-white/15 bg-[#192238] p-6 shadow-2xl">
                  <div className="flex items-center justify-between border-b border-white/10 pb-3 text-xs text-[#bec6dc]">
                    <span>Disconnected Picture</span>
                    <span className="rounded-full bg-rose-500/20 px-2.5 py-0.5 font-semibold text-rose-200">
                      3 upcoming clashes
                    </span>
                  </div>
                  <div className="mt-4 space-y-3">
                    <div className="flex items-center justify-between rounded-xl border border-white/10 bg-[#10172a] p-3.5">
                      <div>
                        <p className="text-sm font-bold text-white">Account balance today</p>
                        <p className="text-xs text-[#bec6dc]">Feels comfortable until Friday</p>
                      </div>
                      <span className="font-heading text-lg font-extrabold text-[#83e2d1]">₦26,400</span>
                    </div>
                    <div className="flex items-center justify-between rounded-xl border border-amber-300/25 bg-amber-950/30 p-3.5">
                      <div>
                        <p className="text-sm font-bold text-amber-100">Unlisted obligations</p>
                        <p className="text-xs text-amber-200/80">Dues + hostel power + data renewal</p>
                      </div>
                      <span className="font-heading text-lg font-extrabold text-amber-200">-₦19,300</span>
                    </div>
                    <div className="flex items-center justify-between rounded-xl border border-rose-400/30 bg-rose-950/35 p-3.5">
                      <div>
                        <p className="text-sm font-bold text-rose-100">If an ₦12,000 purchase happens now</p>
                        <p className="text-xs text-rose-200/80">Shortfall hits before next allowance</p>
                      </div>
                      <span className="font-heading text-lg font-extrabold text-rose-300">-₦4,900</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* SCENE 3 — THE TRANSFORMATION */}
        <section
          ref={transformRef}
          className="relative overflow-hidden bg-gradient-to-b from-[#0d1324] via-[#192238] to-[#f6f7fb] px-5 py-24 sm:px-8 lg:py-32"
        >
          <div className="mx-auto max-w-5xl text-center">
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#83e2d1]">03 · The Transformation</p>
            <h2 className="font-heading mt-3 text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
              From scattered pieces to one calm system.
            </h2>

            {/* Official KobIQ Brand Reveal */}
            <div className="transform-brand-core mx-auto mt-10 flex max-w-xl flex-col items-center rounded-3xl border border-white/20 bg-white p-8 text-[#10172a] shadow-2xl sm:p-10">
              <div className="flex items-center gap-4">
                <Image src={iconMark} alt="KobIQ emblem" className="size-12 rounded-xl shadow-sm" />
                <Image src={logoWordmark} alt="KobIQ" className="h-10 w-auto object-contain" />
              </div>
              <p className="mt-4 text-sm font-medium text-[#515a70]">
                One place to record your reality, plan commitments, save toward goals, discover verified
                opportunities, and optionally connect your bank.
              </p>

              <div className="mt-6 grid w-full grid-cols-2 gap-3 text-left sm:grid-cols-4">
                {[
                  ["Balances", "Known vs unknown"],
                  ["Commitments", "30-day lookahead"],
                  ["Savings", "Reported & confirmed"],
                  ["Banking", "Optional Mono sync"],
                ].map(([title, sub]) => (
                  <div
                    key={title}
                    className="transform-track rounded-xl border border-[#e2e5ef] bg-[#f6f7fb] p-3"
                  >
                    <p className="font-heading text-xs font-extrabold text-[#10172a]">{title}</p>
                    <p className="mt-0.5 text-[11px] text-[#515a70]">{sub}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      </div>
    </MotionConfig>
  );
}

