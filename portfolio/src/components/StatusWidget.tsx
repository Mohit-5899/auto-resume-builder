"use client";

import { useEffect, useState } from "react";

export function StatusWidget() {
  const [time, setTime] = useState<string>("");

  useEffect(() => {
    const fmt = () => {
      const now = new Date();
      const hh = String(now.getUTCHours()).padStart(2, "0");
      const mm = String(now.getUTCMinutes()).padStart(2, "0");
      const ss = String(now.getUTCSeconds()).padStart(2, "0");
      setTime(`${hh}:${mm}:${ss} UTC`);
    };
    fmt();
    const id = setInterval(fmt, 1000);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="fixed bottom-5 right-5 z-40 hidden md:flex items-center gap-3 bg-[color:var(--color-paper-2)] border border-[color:var(--color-rule-strong)] px-4 py-2 backdrop-blur-md shadow-[0_8px_24px_-8px_rgba(40,30,15,0.15)]">
      <span className="pulse-dot relative">
        <span className="block w-1.5 h-1.5 rounded-full bg-[color:var(--color-accent)]" />
      </span>
      <span className="font-mono text-[11px] tracking-[0.12em] text-[color:var(--color-ink-mute)]">
        AGENT IDLE · {time || "--:--:-- UTC"}
      </span>
    </div>
  );
}
