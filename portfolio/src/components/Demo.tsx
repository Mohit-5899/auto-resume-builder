import { SectionLabel } from "./Problem";

const BULLETS = [
  {
    selected: true,
    project: "auto-resume-builder",
    text: "Built a JSON-Resume → Jinja2 → tectonic pipeline rendering byte-identical PDFs.",
    evidence: "[a1b2c3d, PR#4]",
  },
  {
    selected: false,
    project: "metatrader-mcp-server",
    text: "Shipped 3 trading indicators behind an MCP server consumed by Claude Desktop.",
    evidence: "[5e6f7a8]",
  },
  {
    selected: true,
    project: "notebooklm-py",
    text: "Reduced retrieval latency 38% by switching to a hybrid SPLADE + dense reranker.",
    evidence: "[c4d5e6f, PR#12]",
  },
  {
    selected: false,
    project: "mindframe",
    text: "Migrated worker queue from Celery to a thin Postgres-backed BullMQ clone.",
    evidence: "[9a0b1c2]",
  },
];

export function Demo() {
  return (
    <section className="border-t border-[color:var(--color-rule)]">
      <div className="mx-auto max-w-[1280px] px-6 lg:px-12 py-24">
        <SectionLabel roman="V." title="Sunday, 09:01 AM" />

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 mt-12">
          <div className="lg:col-span-5">
            <h2 className="font-display text-[56px] lg:text-[68px] leading-[0.95] text-[color:var(--color-bone)] mb-8">
              The whole<br />
              ritual,<br />
              <em className="text-[color:var(--color-citron)]">in a tap.</em>
            </h2>
            <p className="font-serif text-[18px] leading-[1.5] text-[color:var(--color-bone-mute)] mb-6 max-w-[440px]">
              No app to install. No dashboard to log into. Telegram pushes the
              week's drafts to your phone. You tap the ones worth keeping. The
              tool commits the diff and goes silent until next Sunday.
            </p>
            <p className="font-mono text-[12px] tracking-[0.05em] text-[color:var(--color-bone-mute)] leading-relaxed max-w-[440px]">
              ▶ runs as a launchd agent.{"  "}
              ▶ blocks max 30 minutes for input.{"  "}
              ▶ idempotent — the week marker prevents double-prompts.
            </p>
          </div>

          {/* Telegram-style mock */}
          <div className="lg:col-span-7">
            <div className="bg-[#0F1419] border border-[color:var(--color-rule)] shadow-[0_30px_60px_-15px_rgba(0,0,0,0.6)]">
              {/* phone header */}
              <div className="flex items-center justify-between px-4 py-3 border-b border-[#1d2730]">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 bg-[color:var(--color-citron)] flex items-center justify-center text-[color:var(--color-ink)] font-mono font-bold text-sm">
                    ▍
                  </div>
                  <div>
                    <div className="font-mono text-[13px] text-white">@autoresumemainbot</div>
                    <div className="font-mono text-[10px] text-[#7d8f9c]">bot · online</div>
                  </div>
                </div>
                <div className="font-mono text-[11px] text-[#7d8f9c]">9:01</div>
              </div>

              {/* message */}
              <div className="px-4 py-5 space-y-3">
                <div className="bg-[#182229] p-4 max-w-[460px]">
                  <div className="font-mono text-[11px] text-[color:var(--color-citron)] mb-2 tracking-[0.1em]">
                    📋 2026-W18 — 4 candidate bullets
                  </div>
                  <div className="font-mono text-[12px] text-[#c5d2dc] mb-4 leading-relaxed">
                    Tap the ones to add to your resume, then{" "}
                    <span className="text-[color:var(--color-citron)]">Save selected</span>.
                    <br />
                    Verified: 4/4
                  </div>

                  <div className="space-y-2">
                    {BULLETS.map((b) => (
                      <button
                        key={b.text}
                        className="w-full text-left flex items-start gap-2 px-3 py-2 bg-[#0f1c24] hover:bg-[#152732] border border-[#1d2f3c] transition-colors"
                      >
                        <span className="font-mono text-[11px] text-[color:var(--color-citron)] mt-px shrink-0">
                          {b.selected ? "☑" : "☐"}
                        </span>
                        <span className="font-mono text-[11px] text-[#c5d2dc] leading-[1.5]">
                          <span className="text-[color:var(--color-citron)]">
                            {b.project}
                          </span>{" "}
                          — {b.text}{" "}
                          <span className="text-[#5a6b76]">{b.evidence}</span>
                        </span>
                      </button>
                    ))}
                  </div>

                  <div className="flex gap-2 mt-3">
                    <button className="flex-1 bg-[color:var(--color-citron)] text-[color:var(--color-ink)] font-mono text-[12px] tracking-[0.05em] py-2 hover:bg-[color:var(--color-citron-deep)] transition-colors">
                      💾 Save selected
                    </button>
                    <button className="px-4 bg-[#1d2f3c] text-[#c5d2dc] font-mono text-[12px] tracking-[0.05em] py-2 hover:bg-[#264052] transition-colors">
                      ⏭ Skip
                    </button>
                  </div>
                </div>

                <div className="font-mono text-[10px] text-[#5a6b76] text-right">
                  ✓✓ 9:01
                </div>
              </div>
            </div>

            <p className="font-mono text-[11px] tracking-[0.18em] text-[color:var(--color-bone-mute)] mt-4 uppercase">
              ▍ rendered preview · pixels ≈ real
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
