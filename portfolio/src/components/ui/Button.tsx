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
  const styles: Record<Variant, string> = {
    primary:
      "btn-base bg-[color:var(--color-accent)] text-[color:var(--color-paper)] border-[color:var(--color-accent)] hover:bg-[color:var(--color-accent-deep)] hover:border-[color:var(--color-accent-deep)]",
    ghost:
      "btn-base bg-transparent text-[color:var(--color-ink)] border-[color:var(--color-rule-strong)] hover:border-[color:var(--color-accent)] hover:text-[color:var(--color-accent)]",
  };

  const props = external
    ? { target: "_blank", rel: "noopener noreferrer" }
    : {};

  return (
    <Link href={href} {...props} className={cx(styles[variant], className)}>
      {children}
    </Link>
  );
}
