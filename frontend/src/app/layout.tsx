
import "@fontsource-variable/dm-sans";
import "@fontsource-variable/manrope";

import type { Metadata } from "next";
import "./globals.css";

import { Offline } from "@/components/offline";

export const metadata: Metadata = {
  title: "KobIQ — Student Finance, With Intelligence",
  description:
    "Organise irregular allowances, expenses, commitments, savings goals, opportunities, and optional connected banking with KobIQ.",
};

export default function Layout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="root">
      <body className="antialiased selection:bg-[#4955c2]/20 selection:text-[#10172a]">
        <Offline />
        {children}
      </body>
    </html>
  );
}
