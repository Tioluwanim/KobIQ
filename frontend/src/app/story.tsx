"use client";
import { useEffect, useRef, useState } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
export function Story({ chapters }: { chapters: string[][] }) {
  const root = useRef<HTMLElement>(null);
  const [active, setActive] = useState(0);
  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      gsap.utils.toArray<HTMLElement>("article").forEach((el, i) =>
        ScrollTrigger.create({ trigger: el, start: "top 60%", end: "bottom 60%", onToggle: s => s.isActive && setActive(i) }));
    }, root);
    return () => ctx.revert();
  }, []);
  return (
    <section id="product" ref={root} className="grid gap-8 py-12 md:grid-cols-2">
      <div aria-hidden className="sticky top-24 hidden h-72 place-content-center rounded-3xl bg-navy text-center text-white md:grid">
        <div className="mx-auto mb-4 size-5 rounded-full bg-teal" />
        <p className="text-4xl font-extrabold">{chapters[active][0]}</p>
      </div>
      <div>{chapters.map(([title, text]) => <article key={title} className="flex min-h-[45vh] flex-col justify-center"><h2 className="text-3xl font-extrabold">{title}</h2><p className="mt-3 text-ink">{text}</p></article>)}</div>
    </section>
  );
}
