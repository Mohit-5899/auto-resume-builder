import { SectionLabel } from "./Problem";

const STEPS = [
  {
    n: "01",
    name: "Scan",
    when: "Sun 09:00",
    detail: "git log + GitHub GraphQL + WakaTime",
    body:
      "A launchd agent fires every Sunday morning, walks your local repos and your GitHub contributions for the prior ISO week, and writes an immutable snapshot.",
    code: "$ scan --week 2026-W18\n6 projects · 41 commits · 2 PRs",
  },
  {
    n: "02",
    name: "Draft",
    when: "≈ 8 seconds",
    detail: "DeepSeek via OpenRouter",
    body:
      "A cheap LLM reads commit subjects and READMEs and proposes resume bullets. Each one is regex-gated for an action verb, a tech token, an evidence ID, and length — or it is dropped before it is ever shown.",
    code: '"Built hybrid SPLADE retrieval,\n raising recall 35%."  [a1b2c3d]',
  },
  {
    n: "03",
    name: "Confirm",
    when: "Telegram",
    detail: "InlineKeyboard, 30-min timeout",
    body:
      "The week's drafts land on your phone as a checklist. Tap the bullets you want; tap Save. The system never writes to your resume without an explicit human gesture.",
    code: "[ x ] auto-resume-builder\n[   ] notebooklm-py",
  },
  {
    n: "04",
    name: "Tailor",
    when: "On demand",
    detail: "Claude Sonnet 4.6, prompt-cached",
    body:
      "Drop a job description into a file. The smart model re-orders, re-words, and selects from your master profile — and never invents — emitting a tailored PDF in roughly forty seconds with a printed ATS keyword report.",
    code: "$ tailor jd.txt\n74% match (17/23 keywords) · 40.4s",
  },
];

export function HowItWorks() {
  return (
    <section id="flow" className="border-t border-[color:var(--color-rule)]">
      <div className="mx-auto max-w-[1280px] px-6 lg:px-12 py-24">
        <SectionLabel roman="II." title="How it works" />

        {/* compact pipeline overview */}
        <div className="mt-14 flow-grid">
          {STEPS.map((s) => (
            <div key={s.n} className="flow-cell">
              <div className="flex items-baseline justify-between mb-2">
                <span className="font-mono text-[11px] tracking-[0.18em] text-[color:var(--color-ink-mute)]">
                  {s.n}
                </span>
                <span className="font-mono text-[10px] tracking-[0.1em] text-[color:var(--color-accent)]">
                  {s.when}
                </span>
              </div>
              <h3 className="font-display text-[36px] text-[color:var(--color-ink)] leading-none">
                {s.name}.
              </h3>
              <p className="font-mono text-[10px] tracking-[0.12em] text-[color:var(--color-ink-mute)] mt-3 uppercase">
                {s.detail}
              </p>
            </div>
          ))}
        </div>

        {/* detailed step cards */}
        <ol className="mt-16 grid grid-cols-1 lg:grid-cols-2 gap-px bg-[color:var(--color-rule)] border border-[color:var(--color-rule)]">
          {STEPS.map((step) => (
            <li key={step.n} className="bg-[color:var(--color-paper-2)] p-8 lg:p-10">
              <div className="flex items-baseline justify-between mb-5">
                <span className="font-display italic text-[44px] text-[color:var(--color-accent)] leading-none">
                  {step.n}
                </span>
                <span className="label">{step.detail}</span>
              </div>
              <h3 className="font-display text-[40px] leading-[1] mb-5 text-[color:var(--color-ink)]">
                {step.name}.
              </h3>
              <p className="font-serif text-[18px] leading-[1.5] text-[color:var(--color-ink-mute)] mb-6 max-w-[520px]">
                {step.body}
              </p>
              <pre className="font-mono text-[12px] leading-[1.6] text-[color:var(--color-ink)] bg-[color:var(--color-paper-3)] p-4 border-l-2 border-[color:var(--color-accent)] whitespace-pre-wrap">
                {step.code}
              </pre>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
