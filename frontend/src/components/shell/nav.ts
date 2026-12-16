import { Compass, Coins, CreditCard, FlaskConical, House, Landmark, ListChecks, Orbit, PiggyBank, Settings, ShieldCheck, type LucideIcon } from "lucide-react";

export type NavItem = { href: string; label: string; icon: LucideIcon; exact?: boolean };

/** Five primary destinations: bottom nav on mobile, top group of the sidebar on desktop. */
export const primaryNav: NavItem[] = [
  { href: "/app", label: "Home", icon: House, exact: true },
  { href: "/app/twin", label: "Twin", icon: Orbit },
  { href: "/app/protect", label: "Protect", icon: ShieldCheck },
  { href: "/app/opportunities", label: "Opportunities", icon: Compass },
  { href: "/app/activity", label: "Activity", icon: ListChecks },
];

/** Reached from Home, Settings and the desktop sidebar; deliberately not in the bottom nav. */
export const secondaryNav: NavItem[] = [
  { href: "/app/money", label: "Money", icon: Coins },
  { href: "/app/plans", label: "Savings", icon: PiggyBank },
  { href: "/app/simulate", label: "Simulation", icon: FlaskConical },
  { href: "/app/banks", label: "Bank connections", icon: Landmark },
  { href: "/app/pay", label: "Pay", icon: CreditCard },
  { href: "/app/settings", label: "Settings", icon: Settings },
];

export const isActive = (pathname: string, item: NavItem) =>
  item.exact ? pathname === item.href : pathname === item.href || pathname.startsWith(item.href + "/");
