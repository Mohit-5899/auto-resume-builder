import Link from "next/link";
import { REPO_URL } from "@/lib/utils";

export function Nav() {
  return (
    <nav className="sticky top-0 z-50 backdrop-blur-md bg-[color:var(--color-paper)]/80 border-b border-[color:var(--color-rule)]">
      <div className="mx-auto max-w-[1280px] px-6 lg:px-12 py-3 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-2 group">
          <span className="font-mono text-[12px] tracking-[0.22em] text-[color:var(--color-ink-mute)] group-hover:text-[color:var(--color-accent)] transition-colors">
            ▍
          </span>
          <span className="font-mono text-[13px] tracking-[0.05em] text-[color:var(--color-ink)]">
            career-autopilot
          </span>
        </Link>

        <ul className="hidden md:flex items-center gap-7 font-mono text-[12px] uppercase tracking-[0.18em] text-[color:var(--color-ink-mute)]">
          <li>
            <a href="#problem" className="hover:text-[color:var(--color-ink)] transition-colors">
              I. Problem
            </a>
          </li>
          <li>
            <a href="#flow" className="hover:text-[color:var(--color-ink)] transition-colors">
              II. Flow
            </a>
          </li>
          <li>
            <a href="#guarantee" className="hover:text-[color:var(--color-ink)] transition-colors">
              III. Guarantee
            </a>
          </li>
          <li>
            <a href="#install" className="hover:text-[color:var(--color-ink)] transition-colors">
              VI. Install
            </a>
          </li>
          <li>
            <a href="#pricing" className="hover:text-[color:var(--color-ink)] transition-colors">
              VII. Pricing
            </a>
          </li>
        </ul>

        <Link
          href={REPO_URL}
          target="_blank"
          rel="noopener noreferrer"
          className="font-mono text-[12px] uppercase tracking-[0.18em] text-[color:var(--color-ink)] border border-[color:var(--color-rule-strong)] px-3 py-1.5 hover:border-[color:var(--color-accent)] hover:text-[color:var(--color-accent)] transition-colors"
        >
          ★ GitHub
        </Link>
      </div>
    </nav>
  );
}
