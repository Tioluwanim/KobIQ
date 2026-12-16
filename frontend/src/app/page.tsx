import { LandingNavbar } from "@/components/landing/navbar";
import { CinematicOpening } from "@/components/landing/cinematic-opening";
import { IntroducingKobiq } from "@/components/landing/introducing-kobiq";
import { PillarsShowcase } from "@/components/landing/pillars-showcase";
import { NovacPaymentsScene } from "@/components/landing/novac-payments-scene";
import { ConnectBankScene } from "@/components/landing/connect-bank-scene";
import { FaqTrust } from "@/components/landing/faq-trust";
import { ClosingExperience } from "@/components/landing/closing-experience";

export default function Home() {
  return (
    <div className="min-h-screen bg-[#f6f7fb]">
      <LandingNavbar />
      <main>
        <CinematicOpening />
        <IntroducingKobiq />
        <PillarsShowcase />
        <NovacPaymentsScene />
        <ConnectBankScene />
        <FaqTrust />
        <ClosingExperience />
      </main>
    </div>
  );
}
