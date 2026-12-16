import Image from "next/image";
import Link from "next/link";
import horizontal from "../../public/brand/logo-horizontal.png";
import horizontalDark from "../../public/brand/logo-horizontal-dark.png";
import horizontalMono from "../../public/brand/logo-horizontal-mono.png";
import horizontalMonoWhite from "../../public/brand/logo-horizontal-mono-white.png";
import symbol from "../../public/brand/symbol.png";
import symbolDark from "../../public/brand/symbol-dark.png";
import symbolMono from "../../public/brand/symbol-mono.png";
import symbolMonoWhite from "../../public/brand/symbol-mono-white.png";

/**
 * Single place that maps placement -> logo file. Swap the imports above to replace the brand
 * without touching components. See docs/frontend-design-system.md for which variant goes where.
 * `surface` is the background the logo sits on: "light" (default) or "dark".
 */
const files = {
  horizontal: { light: horizontal, dark: horizontalDark, mono: { light: horizontalMono, dark: horizontalMonoWhite } },
  symbol: { light: symbol, dark: symbolDark, mono: { light: symbolMono, dark: symbolMonoWhite } },
};

export function BrandLogo({
  href = "/",
  surface = "light",
  size = "md",
  variant = "horizontal",
  mono = false,
  priority = false,
}: {
  href?: string | null;
  surface?: "light" | "dark";
  size?: "sm" | "md" | "lg";
  variant?: "horizontal" | "symbol";
  mono?: boolean;
  priority?: boolean;
}) {
  const set = files[variant];
  const src = mono ? set.mono[surface] : set[surface];
  const heights = variant === "symbol"
    ? { sm: "h-7", md: "h-8", lg: "h-11" }
    : { sm: "h-7", md: "h-8 sm:h-9", lg: "h-10 sm:h-12" };
  const img = <Image src={src} alt="KobIQ" className={`${heights[size]} w-auto`} priority={priority} />;
  if (!href) return <span className="inline-flex items-center">{img}</span>;
  return (
    <Link href={href} aria-label="KobIQ home" className="inline-flex items-center rounded-lg focus-visible:outline-offset-4">
      {img}
    </Link>
  );
}
