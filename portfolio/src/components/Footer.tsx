import { Button } from "@/components/ui/Button";
import { REPO_URL, RESUME_PDF } from "@/lib/utils";

export function Footer() {
  return (
    <footer className="border-t border-[color:var(--color-rule)]">
      {/* big CTA band */}
      <div className="mx-auto max-w-[1280px] px-6 lg:px-12 py-32 text-center">
        <p className="font-mono text-[11px] tracking-[0.22em] text-[color:var(--color-citron)] mb-8">
          IX. ONE LAST THING
        </p>
        <h2 className="font-display text-[12vw] md:text-[8vw] lg:text-[140px] leading-[0.92] tracking-[-0.02em] text-[color:var(--color-bone)]">
          Stop polishing<br />
          <em className="text-[color:var(--color-citron)]">your resume.</em>
        </h2>
        <p className="font-serif italic text-2xl lg:text-3xl text-[color:var(--color-bone-mute)] mt-8 mb-12 max-w-[680px] mx-auto leading-[1.3]">
          Let it polish itself. You did the work — let the agent remember it.
        </p>
        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <Button href={REPO_URL} external variant="primary">
            ★ Clone on GitHub
          </Button>
          <Button href={RESUME_PDF} external variant="ghost">
            ↓ See a sample
          </Button>
        </div>
      </div>

      {/* commit-message-style footer */}
      <div className="border-t border-[color:var(--color-rule)] bg-[color:var(--color-ink-2)]">
        <div className="mx-auto max-w-[1280px] px-6 lg:px-12 py-8">
          <pre className="font-mono text-[11px] leading-[1.7] text-[color:var(--color-bone-mute)] whitespace-pre-wrap">
{`commit ${shortHash()}
Author: Mohit Mandawat <mohitmandawat16@gmail.com>
Date:   ${new Date().toUTCString()}

    feat: ship career-autopilot landing page

    A page made by hand for tools made by code.
    MIT, no telemetry, no funnel, no newsletter.`}
          </pre>
          <div className="mt-6 flex flex-col md:flex-row md:items-center md:justify-between gap-3 pt-6 border-t border-[color:var(--color-rule)]">
            <span className="font-mono text-[11px] text-[color:var(--color-bone-mute)] tracking-[0.1em]">
              © MMXXVI · MIT · v0.1.0
            </span>
            <span className="font-mono text-[11px] text-[color:var(--color-bone-mute)] tracking-[0.1em]">
              <span className="text-[color:var(--color-citron)]">▍</span>{" "}
              built with restraint
            </span>
          </div>
        </div>
      </div>
    </footer>
  );
}

function shortHash() {
  // Stable, build-time random short SHA-ish — looks like a real commit.
  const chars = "0123456789abcdef";
  let h = "";
  for (let i = 0; i < 7; i++) {
    h += chars[Math.floor(((i * 9301 + 49297) % 233280) / 233280 * 16)] || "a";
  }
  // Hard-coded pretty hash for determinism.
  return "f2c3a91";
}
