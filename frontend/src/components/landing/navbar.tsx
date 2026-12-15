"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Menu, X } from "lucide-react";
import { BrandLogo } from "@/components/brand-logo";

const navLinks = [
  { href: "#the-problem", label: "The Problem" },
  { href: "#meet-kobiq", label: "Meet KobIQ" },
  { href: "#pillars", label: "Protect · Manage · Grow" },
  { href: "#connect-bank", label: "Connect Bank" },
];

export function LandingNavbar() {
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 40);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header
      className={`fixed inset-x-0 top-0 z-50 transition-all duration-300 ${
        scrolled
          ? "border-b border-white/10 bg-[#10172a]/90 py-3 backdrop-blur-md shadow-lg"
          : "bg-transparent py-4"
      }`}
    >
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 sm:px-8">
        <BrandLogo surface="dark" size="sm" priority />

        <nav aria-label="Primary" className="hidden items-center gap-7 lg:flex">
          {navLinks.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="text-sm font-medium text-[#bec6dc] transition-colors hover:text-white"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          <Link
            href="/login"
            className="btn border border-white/20 bg-white/5 px-4 text-sm text-white hover:bg-white/15"
          >
            Sign in
          </Link>
          <Link href="/register" className="btn btn-brand px-5 text-sm shadow-md shadow-[#4955c2]/30">
            Get started
          </Link>
        </div>

        <button
          type="button"
          aria-label={open ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={open}
          onClick={() => setOpen((v) => !v)}
          className="grid size-11 place-items-center rounded-xl border border-white/15 bg-white/10 text-white md:hidden"
        >
          {open ? <X className="size-5" /> : <Menu className="size-5" />}
        </button>
      </div>

      {open && (
        <div className="border-t border-white/10 bg-[#10172a] px-5 py-5 md:hidden">
          <div className="flex flex-col gap-3">
            {navLinks.map((item) => (
              <a
                key={item.href}
                href={item.href}
                onClick={() => setOpen(false)}
                className="rounded-lg px-2 py-2 text-sm font-medium text-[#f0f2ff] hover:bg-white/10"
              >
                {item.label}
              </a>
            ))}
            <div className="mt-2 grid grid-cols-2 gap-3 pt-2 border-t border-white/10">
              <Link
                href="/login"
                onClick={() => setOpen(false)}
                className="btn border border-white/20 bg-white/5 text-white"
              >
                Sign in
              </Link>
              <Link href="/register" onClick={() => setOpen(false)} className="btn btn-brand">
                Get started
              </Link>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}

