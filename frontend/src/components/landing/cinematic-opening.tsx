"use client";

import { useEffect, useRef } from "react";
import Image from "next/image";
import Link from "next/link";

import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { MotionConfig, motion } from "motion/react";

import {
  ArrowDown,
  ArrowRight,
  CalendarClock,
  Receipt,
  Sparkles,
  TrendingUp,
  Wallet,
  Zap,
} from "lucide-react";

import iconMark from "../../app/icon.png";
import logoWordmark from "../../../public/brand/logo.png";

/**
 * Landing-page hero. Preview figures are illustrative and are not fetched
 * from a user's account.
 */
export function CinematicOpening() {
  const sectionRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const section = sectionRef.current;
    if (!section || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      return;
    }

    gsap.registerPlugin(ScrollTrigger);

    const context = gsap.context(() => {
      gsap.utils.toArray<HTMLElement>("[data-gsap-reveal]").forEach((element, index) => {
        gsap.fromTo(
          element,
          { autoAlpha: 0, y: 22 },
          {
            autoAlpha: 1,
            y: 0,
            duration: 0.75,
            delay: Math.min(index * 0.07, 0.28),
            ease: "power3.out",
            scrollTrigger: {
              trigger: element,
              start: "top 91%",
              once: true,
            },
          },
        );
      });
    }, section);

    return () => context.revert();
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <section
        ref={sectionRef}
        aria-labelledby="kobiq-hero-title"
        className="relative isolate overflow-hidden bg-[#10172a] px-5 pb-20 pt-32 text-white sm:px-8 sm:pb-24 sm:pt-36 lg:min-h-[760px] lg:pb-28 lg:pt-40"
      >
        <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10 overflow-hidden">
          <div className="absolute -right-32 -top-40 size-[28rem] rounded-full bg-[#4955c2]/25 blur-3xl sm:size-[38rem]" />
          <div className="absolute -bottom-48 -left-32 size-[28rem] rounded-full bg-[#087568]/20 blur-3xl sm:size-[36rem]" />
          <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.035)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.035)_1px,transparent_1px)] bg-[size:56px_56px] opacity-30 [mask-image:linear-gradient(to_bottom,black,transparent_88%)]" />
        </div>

        <div className="mx-auto grid max-w-7xl items-center gap-14 lg:grid-cols-[1.02fr_0.98fr] lg:gap-16">
          <div className="max-w-2xl">
            <div
              data-gsap-reveal
              className="inline-flex items-center gap-2 rounded-full border border-[#83e2d1]/25 bg-[#153e3d]/70 px-3.5 py-2 text-xs font-bold tracking-wide text-[#a8eee2]"
            >
              <span className="grid size-6 place-items-center rounded-full bg-white/10">
                <Image src={iconMark} alt="" width={18} height={18} />
              </span>
              BUILT AROUND REAL STUDENT LIFE
            </div>

            <h1
              id="kobiq-hero-title"
              data-gsap-reveal
              className="font-heading mt-7 text-[2.7rem] font-extrabold leading-[1.08] tracking-[-0.045em] text-white sm:text-5xl lg:text-[4.35rem]"
            >
              Make better money moves
              <span className="block text-[#83e2d1]">through campus life.</span>
            </h1>

            <p data-gsap-reveal className="mt-6 max-w-xl text-base leading-relaxed text-slate-300 sm:text-lg">
              Plan semester allowances, track daily campus spending, and stay ahead of bills
              without spreadsheets or guesswork.
            </p>

            <div data-gsap-reveal className="mt-9 flex flex-wrap items-center gap-4">
              <Link
                href="/register"
                className="inline-flex items-center gap-2 rounded-full bg-[#83e2d1] px-6 py-3.5 text-sm font-bold text-[#0b1726] transition hover:bg-[#a8eee2] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#83e2d1]"
              >
                Get started free
                <ArrowRight className="size-4" aria-hidden="true" />
              </Link>

              <a
                href="#how-it-works"
                className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-5 py-3.5 text-sm font-semibold text-white transition hover:border-white/30 hover:bg-white/10 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white"
              >
                See how it works
                <ArrowDown className="size-4 text-[#83e2d1]" aria-hidden="true" />
              </a>
            </div>

            <div
              data-gsap-reveal
              className="mt-10 flex flex-wrap items-center gap-6 border-t border-white/10 pt-6 text-xs text-slate-400"
            >
              <span className="inline-flex items-center gap-2">
                <Wallet className="size-4 text-[#83e2d1]" aria-hidden="true" />
                Semester &amp; weekly pacing
              </span>
              <span className="inline-flex items-center gap-2">
                <CalendarClock className="size-4 text-[#83e2d1]" aria-hidden="true" />
                Upcoming bill alerts
              </span>
              <span className="inline-flex items-center gap-2">
                <Sparkles className="size-4 text-[#83e2d1]" aria-hidden="true" />
                Illustrative sample preview
              </span>
            </div>
          </div>

          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.65, ease: "easeOut" }}
            className="w-full"
          >
            <div className="rounded-3xl border border-white/10 bg-slate-900/80 p-6 shadow-2xl backdrop-blur sm:p-7">
              <div className="flex items-center justify-between gap-4 border-b border-white/10 pb-4">
                <div className="flex items-center gap-2.5">
                  <Image
                    src={logoWordmark}
                    alt="KobIQ"
                    width={96}
                    height={28}
                    className="h-6 w-auto object-contain"
                  />
                  <span className="rounded-full bg-white/10 px-2.5 py-0.5 text-[11px] font-medium text-slate-300">
                    Sample view
                  </span>
                </div>
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#83e2d1]">
                  <TrendingUp className="size-3.5" aria-hidden="true" />
                  On track · Semester wk 6
                </span>
              </div>

              <div className="mt-5 grid gap-4 sm:grid-cols-2">
                <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>Safe weekly allowance</span>
                    <Zap className="size-4 text-[#83e2d1]" aria-hidden="true" />
                  </div>
                  <p className="mt-2 text-2xl font-bold tracking-tight text-white">$145.00</p>
                  <p className="mt-1 text-xs text-slate-400">Illustrative pacing for dining &amp; transit</p>
                </div>

                <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>Next scheduled expense</span>
                    <Receipt className="size-4 text-[#83e2d1]" aria-hidden="true" />
                  </div>
                  <p className="mt-2 text-2xl font-bold tracking-tight text-white">$64.00</p>
                  <p className="mt-1 text-xs text-slate-400">Lab manual &amp; print credit (sample)</p>
                </div>
              </div>

              <div className="mt-4 rounded-2xl border border-[#83e2d1]/20 bg-[#153e3d]/40 p-4 text-xs text-slate-200">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-[#a8eee2]">Sample runway check</span>
                  <span>8 weeks left in term</span>
                </div>
                <p className="mt-1.5 text-slate-300">
                  Values shown above are illustrative placeholders to demonstrate how KobIQ frames
                  student cash flow.
                </p>
              </div>
            </div>
          </motion.div>
        </div>
      </section>
    </MotionConfig>
  );
}
