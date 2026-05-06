import { Button } from "@/components/ui/Button";
import { REPO_URL, RESUME_PDF } from "@/lib/utils";

export function Hero() {
  return (
    <section className="mx-auto max-w-[1280px] px-6 lg:px-12 pt-20 lg:pt-28 pb-24">
      <div className="reveal reveal-1 mb-8 flex items-center gap-3">
        <span className="font-mono text-[11px] tracking-[0.22em] text-[color:var(--color-citron)]">
          ▶ MMXXVI · DEVELOPER TOOLS
        </span>
        <span className="hidden md:inline-block flex-1 h-px bg-[color:var(--color-rule)] max-w-[160px]" />
        <span className="font-mono text-[11px] tracking-[0.22em] text-[color:var(--color-bone-mute)]">
          v0.1.0 · MIT
        </span>
      </div>

      <h1 className="reveal reveal-2 font-display text-[14vw] md:text-[10vw] lg:text-[160px] leading-[0.92] tracking-[-0.02em] text-[color:var(--color-bone)]">
        Your career,<br />
        <span className="text-[color:var(--color-citron)]">on autopilot</span>
        <span className="cursor inline-block ml-2 align-baseline" />
      </h1>

      <div className="reveal reveal-3 mt-12 grid grid-cols-1 lg:grid-cols-12 gap-8">
        <p className="lg:col-span-7 lg:col-start-1 font-serif text-2xl lg:text-[28px] leading-[1.35] text-[color:var(--color-bone)] max-w-[640px]">
          A local-first agent that watches your code, drafts resume bullets the
          minute you ship them, and produces JD-tailored PDFs with{" "}
          <em className="text-[color:var(--color-citron)]">cited evidence</em>{" "}
          — never invented metrics.
        </p>

        <div className="lg:col-span-5 lg:col-start-8 flex flex-col gap-4 lg:items-end">
          <div className="flex flex-col sm:flex-row gap-3">
            <Button href={REPO_URL} external variant="primary">
              ★ View on GitHub
            </Button>
            <Button href={RESUME_PDF} external variant="ghost">
              ↓ Sample resume
            </Button>
          </div>
          <p className="font-mono text-[11px] tracking-[0.15em] text-[color:var(--color-bone-mute)] text-right max-w-[280px]">
            <span className="text-[color:var(--color-citron)]">$</span> brew install tectonic && uv sync
          </p>
        </div>
      </div>

      <div className="reveal reveal-4 mt-24 grid grid-cols-2 md:grid-cols-4 gap-px bg-[color:var(--color-rule)] border border-[color:var(--color-rule)]">
        <Stat label="Lines drafted" value="0 invented" />
        <Stat label="ATS match" value="74%" emphasis />
        <Stat label="Cost / month" value="≈ $1.00" />
        <Stat label="Tests" value="95 ✓" />
      </div>
    </section>
  );
}

function Stat({
  label,
  value,
  emphasis = false,
}: {
  label: string;
  value: string;
  emphasis?: boolean;
}) {
  return (
    <div className="bg-[color:var(--color-ink)] p-5 lg:p-7 flex flex-col gap-2">
      <span className="label">{label}</span>
      <span
        className={
          emphasis
            ? "font-display text-3xl lg:text-5xl text-[color:var(--color-citron)]"
            : "font-display text-3xl lg:text-5xl text-[color:var(--color-bone)]"
        }
      >
        {value}
      </span>
    </div>
  );
}
