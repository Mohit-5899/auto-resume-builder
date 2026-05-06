import { SectionLabel } from "./Problem";

const RULES = [
  {
    n: "01",
    title: "Action verb required",
    body: "First token must match a curated whitelist (Built, Architected, Shipped, Reduced, Optimized…). Verbs that don't appear get dropped before the user ever sees them.",
  },
  {
    n: "02",
    title: "Evidence_ids cited",
    body: "Each bullet links to one or more commit SHAs or PR numbers from the source snapshot. If a bullet has no evidence pointer, the gate kills it.",
  },
  {
    n: "03",
    title: "Two-pass fact check",
    body: "After generation, a separate LLM call asks: 'is this strictly supported by the cited evidence?' Bullets that score `passed: false` are flagged before they reach Telegram.",
  },
  {
    n: "04",
    title: "Privacy by default",
    body: "Repos without a `.career-autopilot.yaml` opt-in file are never scanned. Private repos can be scanned but the project name is paraphrased away.",
  },
  {
    n: "05",
    title: "Closed-book tailoring",
    body: "JD tailoring re-orders and re-phrases the master profile — but the prompt forbids inventing employers, projects, or metrics. If it's not in the source, it's not in the PDF.",
  },
  {
    n: "06",
    title: "Reversible diffs",
    body: "Every confirmed batch becomes a git commit on profile.json. If a bullet feels off, `git revert` is the only undo you ever need.",
  },
];

export function Guarantee() {
  return (
    <section id="guarantee" className="border-t border-[color:var(--color-rule)] bg-[color:var(--color-ink-2)]">
      <div className="mx-auto max-w-[1280px] px-6 lg:px-12 py-24">
        <SectionLabel roman="III." title="The Anti-Hallucination Contract" />

        <div className="mt-12 grid grid-cols-1 lg:grid-cols-12 gap-8">
          <div className="lg:col-span-5">
            <h2 className="font-display text-[56px] lg:text-[72px] leading-[0.95] text-[color:var(--color-bone)] mb-8">
              Six gates,<br />
              <em className="text-[color:var(--color-citron)]">no exceptions.</em>
            </h2>
            <p className="font-serif text-[19px] leading-[1.45] text-[color:var(--color-bone-mute)] max-w-[440px]">
              The fastest way to lose a recruiter's trust is one fabricated metric. The pipeline assumes you would rather skip a week than ship a lie.
            </p>
          </div>

          <ol className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-px bg-[color:var(--color-rule)] border border-[color:var(--color-rule)]">
            {RULES.map((rule) => (
              <li
                key={rule.n}
                className="bg-[color:var(--color-ink-2)] p-6 lg:p-7"
              >
                <div className="flex items-baseline gap-3 mb-3">
                  <span className="font-mono text-[11px] tracking-[0.22em] text-[color:var(--color-citron)]">
                    GATE {rule.n}
                  </span>
                </div>
                <h3 className="font-display italic text-[26px] leading-[1.1] text-[color:var(--color-bone)] mb-3">
                  {rule.title}
                </h3>
                <p className="font-serif text-[15px] leading-[1.5] text-[color:var(--color-bone-mute)]">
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
