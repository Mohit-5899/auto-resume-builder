export function Problem() {
  return (
    <section id="problem" className="border-t border-[color:var(--color-rule)]">
      <div className="mx-auto max-w-[1280px] px-6 lg:px-12 py-24">
        <SectionLabel roman="I." title="The Problem" />

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 mt-12">
          <div className="lg:col-span-5">
            <p className="font-mono text-[12px] uppercase tracking-[0.22em] text-[color:var(--color-bone-mute)] leading-relaxed max-w-[360px]">
              Every senior engineer knows the ritual.
            </p>
          </div>

          <div className="lg:col-span-7 space-y-7 font-serif text-[22px] leading-[1.4] text-[color:var(--color-bone)] max-w-[680px]">
            <p>
              Your resume goes <em className="text-[color:var(--color-citron)]">stale</em> between job hunts.
            </p>
            <p>
              You ship something real on a Tuesday and forget what it was by Friday.
            </p>
            <p>
              When the recruiter pings, you spend three hours scrolling commit
              messages, half-remembering metrics, hand-jiggling LaTeX margins
              at midnight.
            </p>
            <p className="font-display italic text-[36px] leading-[1.15] text-[color:var(--color-bone-mute)]">
              And the resume still misses 40% of the keywords.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}

export function SectionLabel({ roman, title }: { roman: string; title: string }) {
  return (
    <div className="flex items-baseline gap-6">
      <span className="roman text-3xl lg:text-4xl">{roman}</span>
      <span className="font-mono text-[13px] uppercase tracking-[0.22em] text-[color:var(--color-bone)]">
        {title}
      </span>
      <span className="flex-1 h-px bg-[color:var(--color-rule)]" />
    </div>
  );
}
