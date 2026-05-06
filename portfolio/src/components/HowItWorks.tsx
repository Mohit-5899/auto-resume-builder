import { SectionLabel } from "./Problem";

const STEPS = [
  {
    n: "01",
    name: "Scan",
    detail: "git log + GitHub GraphQL + WakaTime",
    body:
      "Sunday at 09:00, launchd fires a discovery sweep across your local repos and your GitHub contributions for the prior ISO week. Privacy is opt-in: only repos that ship a .career-autopilot.yaml are read.",
    code: "$ scan --week 2026-W18\n→ 6 projects · 41 commits · 2 PRs",
  },
  {
    n: "02",
    name: "Draft",
    detail: "Claude / DeepSeek via OpenRouter",
    body:
      "A cheap LLM reads commit subjects + READMEs and proposes bullets. Each one is regex-gated for an action verb, a tech token, an evidence ID, and a 12–25 word length — or it doesn't survive.",
    code: '"Built a hybrid SPLADE retrieval upgrade,\n improving recall by 35% [a1b2c3d]."',
  },
  {
    n: "03",
    name: "Confirm",
    detail: "Telegram inline keyboard",
    body:
      "Every Sunday morning a checklist lands in your Telegram. You tap which bullets to keep. The system never writes to your resume without an explicit human gesture — and a 30-minute timeout if you sleep in.",
    code: "[ ☑ ] auto-resume-builder\n[ ☐ ] notebooklm-py\n[ 💾 Save ] [ ⏭ Skip ]",
  },
  {
    n: "04",
    name: "Tailor",
    detail: "Claude Sonnet 4.6, prompt-cached",
    body:
      "Paste a JD into a file. The smart model re-orders, re-words, and selects from your master profile.json — never invents — and emits a tailored .tex → tectonic → PDF in roughly 40 seconds with an ATS keyword report.",
    code: "$ tailor jd.txt\n✓ 74% (17/23 kw) · 40.4s",
  },
];

export function HowItWorks() {
  return (
    <section id="flow" className="border-t border-[color:var(--color-rule)]">
      <div className="mx-auto max-w-[1280px] px-6 lg:px-12 py-24">
        <SectionLabel roman="II." title="How it works" />

        <div
          className="ascii-flow mt-14 hidden md:block overflow-x-auto"
          dangerouslySetInnerHTML={{
            __html: `        ┌──────────────┐         ┌──────────────┐         ┌──────────────┐         ┌──────────────┐
        │   I. SCAN    │ ───────▶│  II. DRAFT   │ ───────▶│ III. CONFIRM │ ───────▶│  IV. TAILOR  │
        │              │         │              │         │              │         │              │
        │  git log     │         │  LLM bullet  │         │  Telegram    │         │  Sonnet 4.6  │
        │  GH GraphQL  │         │  + verify    │         │  inline kb   │         │  cached prof │
        │  WakaTime    │         │  + gates     │         │  30m timeout │         │  → .tex → PDF│
        └──────────────┘         └──────────────┘         └──────────────┘         └──────────────┘
              ▲                                                  │                       │
              │                                                  ▼                       ▼
         <span class="accent">Sun 09:00</span>                                   <span class="accent">profile.json</span>          <span class="accent">resume.pdf</span>`,
          }}
        />

        <ol className="mt-16 grid grid-cols-1 md:grid-cols-2 gap-px bg-[color:var(--color-rule)] border border-[color:var(--color-rule)]">
          {STEPS.map((step) => (
            <li
              key={step.n}
              className="bg-[color:var(--color-ink)] p-8 lg:p-10 group"
            >
              <div className="flex items-baseline justify-between mb-5">
                <span className="font-display italic text-[44px] text-[color:var(--color-citron)] leading-none">
                  {step.n}
                </span>
                <span className="label">{step.detail}</span>
              </div>
              <h3 className="font-display text-[40px] leading-[1] mb-5 text-[color:var(--color-bone)]">
                {step.name}.
              </h3>
              <p className="font-serif text-[18px] leading-[1.45] text-[color:var(--color-bone-mute)] mb-6 max-w-[520px]">
                {step.body}
              </p>
              <pre className="font-mono text-[12px] leading-[1.6] text-[color:var(--color-bone)] bg-[color:var(--color-ink-2)] p-4 border-l-2 border-[color:var(--color-citron)] whitespace-pre-wrap">
                {step.code}
              </pre>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
