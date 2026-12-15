import Image from "next/image";
import Link from "next/link";
import logo from "../../public/brand/logo.png";

export function BrandLogo({
  href = "/",
  surface = "light",
  size = "md",
  priority = false,
}: {
  href?: string;
  surface?: "light" | "dark";
  size?: "sm" | "md" | "lg";
  priority?: boolean;
}) {
  const heightClass = size === "lg" ? "h-10 sm:h-12" : size === "sm" ? "h-7" : "h-8 sm:h-9";
  const img = (
    <Image
      src={logo}
      alt="KobIQ"
      className={`${heightClass} w-auto object-contain`}
      priority={priority}
    />
  );

  const wrapped =
    surface === "dark" ? (
      <span className="inline-flex items-center rounded-xl bg-white px-3 py-1.5 shadow-sm">
        {img}
      </span>
    ) : (
      <span className="inline-flex items-center">{img}</span>
    );

  if (!href) return wrapped;
  return (
    <Link href={href} aria-label="KobIQ home" className="inline-flex items-center focus-visible:rounded-xl">
      {wrapped}
    </Link>
  );
}

