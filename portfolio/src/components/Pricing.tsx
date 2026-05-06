import { Button } from "@/components/ui/Button";
import { REPO_URL } from "@/lib/utils";
import { SectionLabel } from "./Problem";

export function Pricing() {
  return (
    <section
      id="pricing"
      className="border-t border-[color:var(--color-rule)]"
    >
      <div className="mx-auto max-w-[1280px] px-6 lg:px-12 py-24">
        <SectionLabel roman="VII." title="The ledger" />

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 mt-14 items-end">
          <div className="lg:col-span-7">
            <h2 className="font-display text-[80px] lg:text-[120px] leading-[0.9] text-[color:var(--color-ink)]">
              Free.<br />
              <em className="text-[color:var(--color-accent)]">As in MIT.</em>
            </h2>
          </div>

          <div className="lg:col-span-5 space-y-6">
            <div className="border-t-2 border-[color:var(--color-accent)] pt-6">
              <Row label="License" value="MIT" />
              <Row label="Hosting" value="Your laptop" />
              <Row label="Subscription" value="None" />
              <Row label="Telemetry" value="Zero" />
              <Row label="OpenRouter API" value="≈ $1 / month" emphasis />
            </div>
            <p className="font-serif italic text-[18px] leading-[1.4] text-[color:var(--color-ink-mute)]">
              The only running cost is LLM tokens. Weekly digests run on
              DeepSeek for fractions of a cent. Tailoring against a single
              job description costs roughly five cents.
            </p>
            <div className="pt-2">
              <Button href={REPO_URL} external>
                ★ Clone the repo
              </Button>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function Row({
  label,
  value,
  emphasis = false,
}: {
  label: string;
  value: string;
  emphasis?: boolean;
}) {
  return (
    <div className="flex justify-between items-baseline py-3 border-b border-[color:var(--color-rule)] last:border-b-0">
      <span className="label">{label}</span>
      <span
        className={
          emphasis
            ? "font-display italic text-2xl text-[color:var(--color-accent)]"
            : "font-mono text-[14px] text-[color:var(--color-ink)]"
        }
      >
        {value}
      </span>
    </div>
  );
}
