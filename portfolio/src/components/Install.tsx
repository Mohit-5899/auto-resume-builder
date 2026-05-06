import { Button } from "@/components/ui/Button";
import { REPO_URL } from "@/lib/utils";
import { SectionLabel } from "./Problem";

const STEPS = [
  {
    n: "01",
    title: "Install the tools",
    eta: "≈ 2 min",
    code: "brew install tectonic tokei wakatime-cli gh uv",
    body: "Five binaries via Homebrew. tectonic compiles LaTeX, tokei counts code, wakatime-cli tracks editor time, gh talks to GitHub, uv manages Python.",
  },
  {
    n: "02",
    title: "Clone and sync",
    eta: "≈ 1 min",
    code: "git clone https://github.com/Mohit-5899/auto-resume-builder.git\ncd auto-resume-builder\nuv sync --extra dev",
    body: "Fork-friendly MIT. uv installs every Python dependency in a fresh .venv. No global pollution.",
  },
  {
    n: "03",
    title: "Drop in your OpenRouter key",
    eta: "≈ 1 min",
    code: "cp .env.example .env\n# paste OPENROUTER_API_KEY into .env",
    body: "Sign up free at openrouter.ai. The key starts with sk-or-v1-. The tool charges roughly $1/month at typical use; weekly digests cost fractions of a cent.",
  },
  {
    n: "04",
    title: "Tailor a resume",
    eta: "≈ 40 sec",
    code: 'echo "Senior AI Engineer — Python, RAG, Claude" > jd.txt\nuv run career-autopilot tailor jd.txt --open',
    body: "Drop a job description into a text file, run tailor, and a JD-tailored LaTeX PDF opens with an ATS keyword report. That's the whole loop.",
  },
];

export function Install() {
  return (
    <section
      id="install"
      className="border-t border-[color:var(--color-rule)] bg-[color:var(--color-paper-2)]"
    >
      <div className="mx-auto max-w-[1280px] px-6 lg:px-12 py-24">
        <SectionLabel roman="VI." title="Get started" />

        <div className="mt-12 grid grid-cols-1 lg:grid-cols-12 gap-8 mb-12">
          <h2 className="lg:col-span-7 font-display text-[56px] lg:text-[80px] leading-[0.95] text-[color:var(--color-ink)]">
            Five minutes,
            <br />
            <em className="text-[color:var(--color-accent)]">four commands.</em>
          </h2>
          <p className="lg:col-span-5 lg:col-start-8 font-serif text-[18px] leading-[1.5] text-[color:var(--color-ink-mute)] self-end">
            macOS only for now (uses launchd for the Sunday cron). Linux and
            Windows support is a contribution-friendly issue on the repo —
            roughly a hundred lines of platform-specific code.
          </p>
        </div>

        <ol className="grid grid-cols-1 lg:grid-cols-2 gap-px bg-[color:var(--color-rule)] border border-[color:var(--color-rule)]">
          {STEPS.map((step) => (
            <li
              key={step.n}
              className="bg-[color:var(--color-paper-2)] p-7 lg:p-9 group"
            >
              <div className="flex items-baseline justify-between mb-4">
                <span className="font-display italic text-[40px] text-[color:var(--color-accent)] leading-none">
                  {step.n}
                </span>
                <span className="font-mono text-[10px] tracking-[0.18em] uppercase text-[color:var(--color-ink-mute)]">
                  {step.eta}
                </span>
              </div>
              <h3 className="font-display text-[30px] leading-[1.05] mb-4 text-[color:var(--color-ink)]">
                {step.title}.
              </h3>
              <pre className="font-mono text-[12px] leading-[1.65] text-[color:var(--color-ink)] bg-[color:var(--color-paper-3)] p-4 border-l-2 border-[color:var(--color-accent)] whitespace-pre-wrap mb-4">
                {step.code}
              </pre>
              <p className="font-serif text-[15px] leading-[1.5] text-[color:var(--color-ink-mute)]">
                {step.body}
              </p>
            </li>
          ))}
        </ol>

        <div className="mt-12 grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
          <p className="lg:col-span-7 font-mono text-[12px] tracking-[0.05em] text-[color:var(--color-ink-mute)] leading-[1.7]">
            ↪ Want the Sunday-morning Telegram digest?{" "}
            <a
              href="https://github.com/Mohit-5899/auto-resume-builder#6-optional-set-up-the-telegram-digest"
              target="_blank"
              rel="noopener noreferrer"
              className="text-[color:var(--color-accent)] hover:underline"
            >
              5 more minutes
            </a>{" "}
            via @BotFather, then{" "}
            <span className="bg-[color:var(--color-accent-soft)] text-[color:var(--color-accent-deep)] px-1.5 py-0.5">
              install-cron
            </span>
            .
          </p>
          <div className="lg:col-span-5 flex flex-col sm:flex-row gap-3 lg:justify-end">
            <Button href={REPO_URL} external variant="primary">
              ★ Read the full README
            </Button>
            <Button
              href={`${REPO_URL}/issues/new`}
              external
              variant="ghost"
            >
              ↗ Report an issue
            </Button>
          </div>
        </div>
      </div>
    </section>
  );
}
