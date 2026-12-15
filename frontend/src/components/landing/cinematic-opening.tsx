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
 * The landing-page hero. The figures in the preview are sample values and are
 * deliberately labelled as illustrative; they are not fetched from an account.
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
        {/* Background decoration is not part of the reading order. */}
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
