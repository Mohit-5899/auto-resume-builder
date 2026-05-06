import { SectionLabel } from "./Problem";

const STACK = [
  { name: "Python 3.13", role: "core language" },
  { name: "Pydantic v2", role: "schemas + validation" },
  { name: "Jinja2", role: "LaTeX templating" },
  { name: "Tectonic", role: "single-binary LaTeX engine" },
  { name: "JSON Resume", role: "open data spec" },
  { name: "LiteLLM", role: "provider router" },
  { name: "OpenRouter", role: "Claude · DeepSeek · GPT" },
  { name: "Claude Sonnet 4.6", role: "JD tailoring" },
  { name: "DeepSeek Chat", role: "weekly digest" },
  { name: "python-telegram-bot", role: "inline keyboard" },
  { name: "macOS launchd", role: "Sunday cron" },
  { name: "WakaTime API", role: "time signal" },
  { name: "GitHub GraphQL", role: "contributions" },
  { name: "uv", role: "package manager" },
  { name: "tokei", role: "language stats" },
  { name: "pytest + hypothesis", role: "95 tests" },
];

// duplicate for seamless marquee loop
const TRACK = [...STACK, ...STACK];

export function TechStack() {
  return (
    <section className="border-t border-[color:var(--color-rule)] overflow-hidden">
      <div className="mx-auto max-w-[1280px] px-6 lg:px-12 pt-24 pb-12">
        <SectionLabel roman="VI." title="Engine room" />

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 mt-12 mb-12">
          <h2 className="lg:col-span-5 font-display text-[48px] lg:text-[64px] leading-[0.95] text-[color:var(--color-bone)]">
            Boring tech.<br />
            <em className="text-[color:var(--color-citron)]">Battle-tested.</em>
          </h2>
          <p className="lg:col-span-6 lg:col-start-7 font-serif text-[18px] leading-[1.5] text-[color:var(--color-bone-mute)]">
            No bespoke vector store. No framework-of-the-week. Every layer is a
            single dependency a senior engineer can audit in an afternoon —
            then bend, fork, or replace without reading a 200-page docs site.
          </p>
        </div>
      </div>

      <div className="relative border-y border-[color:var(--color-rule)]">
        {/* edge fades */}
        <div className="absolute left-0 top-0 bottom-0 w-32 bg-gradient-to-r from-[color:var(--color-ink)] to-transparent z-10" />
        <div className="absolute right-0 top-0 bottom-0 w-32 bg-gradient-to-l from-[color:var(--color-ink)] to-transparent z-10" />

        <div className="marquee-track flex gap-3 py-7 whitespace-nowrap">
          {TRACK.map((t, i) => (
            <span
              key={i}
              className="inline-flex items-center gap-3 border border-[color:var(--color-rule)] px-5 py-2.5 bg-[color:var(--color-ink-2)]"
            >
              <span className="font-mono text-[13px] text-[color:var(--color-bone)]">
                {t.name}
              </span>
              <span className="font-mono text-[10px] tracking-[0.18em] uppercase text-[color:var(--color-bone-mute)]">
                {t.role}
              </span>
            </span>
          ))}
        </div>
      </div>
    </section>
  );
}
