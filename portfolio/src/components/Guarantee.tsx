import { SectionLabel } from "./Problem";

const RULES = [
  {
    n: "01",
    title: "Action verb required",
    body:
      "First token must match a curated whitelist. Verbs that don't appear are dropped before the user sees them.",
  },
  {
    n: "02",
    title: "Evidence ID cited",
    body:
      "Each bullet links to a commit SHA or PR number. No evidence pointer, no bullet.",
  },
  {
    n: "03",
    title: "Two-pass fact check",
    body:
      "A separate LLM call asks 'is this strictly supported?' Bullets that don't pass are flagged before Telegram.",
  },
  {
    n: "04",
    title: "Privacy by default",
    body:
      "Repos without a .career-autopilot.yaml opt-in file are never scanned. Private repos can be scanned but never named.",
  },
  {
    n: "05",
    title: "Closed-book tailoring",
    body:
      "JD tailoring re-orders and re-phrases the master profile. The prompt forbids inventing employers, projects, or metrics.",
  },
  {
    n: "06",
    title: "Reversible diffs",
    body:
      "Every confirmed batch is a git commit on profile.json. If a bullet feels off, git revert is the only undo you ever need.",
  },
];

export function Guarantee() {
  return (
    <section
      id="guarantee"
      className="border-t border-[color:var(--color-rule)] bg-[color:var(--color-paper-3)]"
    >
      <div className="mx-auto max-w-[1280px] px-6 lg:px-12 py-24">
        <SectionLabel roman="III." title="The Anti-Hallucination Contract" />

        <div className="mt-12 grid grid-cols-1 lg:grid-cols-12 gap-8">
          <div className="lg:col-span-5">
            <h2 className="font-display text-[56px] lg:text-[72px] leading-[0.95] text-[color:var(--color-ink)] mb-8">
              Six gates,
              <br />
              <em className="text-[color:var(--color-accent)]">no exceptions.</em>
            </h2>
            <p className="font-serif text-[19px] leading-[1.5] text-[color:var(--color-ink-mute)] max-w-[440px]">
              The fastest way to lose a recruiter's trust is one fabricated
              metric. The pipeline assumes you would rather skip a week than
              ship a lie.
            </p>
          </div>

          <ol className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-px bg-[color:var(--color-rule)] border border-[color:var(--color-rule)]">
            {RULES.map((rule) => (
              <li
                key={rule.n}
                className="bg-[color:var(--color-paper-2)] p-6 lg:p-7"
              >
                <div className="flex items-baseline gap-3 mb-3">
                  <span className="font-mono text-[11px] tracking-[0.22em] text-[color:var(--color-accent)]">
                    GATE {rule.n}
                  </span>
                </div>
                <h3 className="font-display italic text-[26px] leading-[1.1] text-[color:var(--color-ink)] mb-3">
                  {rule.title}
                </h3>
                <p className="font-serif text-[15px] leading-[1.5] text-[color:var(--color-ink-mute)]">
                  {rule.body}
                </p>
              </li>
            ))}
          </ol>
        </div>
      </div>
    </section>
  );
}
