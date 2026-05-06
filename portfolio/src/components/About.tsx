import Link from "next/link";
import { PROFILE } from "@/lib/utils";
import { SectionLabel } from "./Problem";

export function About() {
  return (
    <section className="border-t border-[color:var(--color-rule)] bg-[color:var(--color-paper-3)]">
      <div className="mx-auto max-w-[1280px] px-6 lg:px-12 py-24">
        <SectionLabel roman="VIII." title="Built by" />

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 mt-12">
          <div className="lg:col-span-7">
            <h2 className="font-display text-[64px] lg:text-[88px] leading-[0.95] text-[color:var(--color-ink)] mb-8">
              <em className="text-[color:var(--color-accent)]">Mohit</em>{" "}
              Mandawat.
            </h2>
            <p className="font-serif text-[20px] leading-[1.5] text-[color:var(--color-ink-mute)] max-w-[600px] mb-4">
              AI Engineer building production GenAI systems across text, image,
              video, and voice. Previously founding member at Quanta AI Labs;
              currently shipping multi-agent systems at Grovio AI.
            </p>
            <p className="font-serif text-[18px] leading-[1.5] text-[color:var(--color-ink-mute)] max-w-[600px]">
              career-autopilot is the tool I built for myself after one too
              many midnights wrestling LaTeX margins.
            </p>
          </div>

          <ul className="lg:col-span-5 grid grid-cols-1 gap-px bg-[color:var(--color-rule)] border border-[color:var(--color-rule)] self-start">
            <SocialRow href={PROFILE.github} label="GitHub" handle="@Mohit-5899" />
            <SocialRow href={PROFILE.linkedin} label="LinkedIn" handle="mohit-mandawat" />
            <SocialRow href={PROFILE.huggingface} label="HuggingFace" handle="@Mohit5899" />
            <SocialRow
              href={`mailto:${PROFILE.email}`}
              label="Email"
              handle="mohitmandawat16@…"
            />
          </ul>
        </div>
      </div>
    </section>
  );
}

function SocialRow({
  href,
  label,
  handle,
}: {
  href: string;
  label: string;
  handle: string;
}) {
  return (
    <li className="bg-[color:var(--color-paper-2)] hover:bg-[color:var(--color-paper)] transition-colors">
      <Link
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        className="flex items-center justify-between p-5 group"
      >
        <span className="label group-hover:text-[color:var(--color-accent)] transition-colors">
          {label}
        </span>
        <span className="font-mono text-[14px] text-[color:var(--color-ink)]">
          {handle}
          <span className="ml-2 text-[color:var(--color-ink-mute)] group-hover:text-[color:var(--color-accent)] group-hover:translate-x-1 transition-transform inline-block">
            ↗
          </span>
        </span>
      </Link>
    </li>
  );
}
