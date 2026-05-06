import Link from "next/link";
import type { ReactNode } from "react";
import { cx } from "@/lib/utils";

type Variant = "primary" | "ghost";

interface ButtonProps {
  href: string;
  variant?: Variant;
  external?: boolean;
  children: ReactNode;
  className?: string;
}

export function Button({
  href,
  variant = "primary",
  external = false,
  children,
  className,
}: ButtonProps) {
  const base =
    "btn-sheen inline-flex items-center gap-2 px-5 py-3 font-mono text-[13px] uppercase tracking-[0.18em] border transition-colors duration-200";

  const styles: Record<Variant, string> = {
    primary:
      "bg-[var(--color-citron)] text-[var(--color-ink)] border-[var(--color-citron)] hover:bg-[var(--color-citron-deep)] hover:border-[var(--color-citron-deep)]",
    ghost:
      "bg-transparent text-[var(--color-bone)] border-[var(--color-rule)] hover:border-[var(--color-citron)] hover:text-[var(--color-citron)]",
  };

  const props = external
    ? { target: "_blank", rel: "noopener noreferrer" }
    : {};

  return (
    <Link
      href={href}
      {...props}
      className={cx(base, styles[variant], className)}
    >
      {children}
    </Link>
  );
}
