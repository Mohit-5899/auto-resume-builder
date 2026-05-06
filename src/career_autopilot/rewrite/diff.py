"""Render a compact diff between two Profile objects for terminal review."""

from __future__ import annotations

from career_autopilot.data.schema import Profile


def summarize_change(before: Profile, after: Profile) -> str:
    """Return a human-readable summary of what changed across sections."""
    lines: list[str] = []

    # basics.summary
    s_before = (before.basics.summary or "").strip()
    s_after = (after.basics.summary or "").strip()
    if s_before != s_after:
        lines.append("[basics.summary]")
        lines.append(f"  − {s_before[:120]}{'…' if len(s_before) > 120 else ''}")
        lines.append(f"  + {s_after[:120]}{'…' if len(s_after) > 120 else ''}")

    # skills
    sk_before = {(g.name or ""): list(g.keywords) for g in before.skills}
    sk_after = {(g.name or ""): list(g.keywords) for g in after.skills}
    if sk_before != sk_after:
        lines.append("[skills]")
        for name in sk_after:
            old = sk_before.get(name)
            new = sk_after[name]
            if old is None:
                lines.append(f"  + {name}: {', '.join(new[:6])}{'…' if len(new) > 6 else ''}")
            elif old != new:
                added = [k for k in new if k not in old]
                removed = [k for k in old if k not in new]
                changes: list[str] = []
                if added:
                    changes.append(f"+{', '.join(added[:5])}")
                if removed:
                    changes.append(f"−{', '.join(removed[:5])}")
                if changes:
                    lines.append(f"  ~ {name}: {' / '.join(changes)}")
        for name in sk_before:
            if name not in sk_after:
                lines.append(f"  − {name}")

    # work highlights
    for w_after in after.work:
        w_before = next((w for w in before.work if w.name == w_after.name), None)
        if w_before is None:
            lines.append(f"[work + {w_after.name}]")
            continue
        new_bullets = [b for b in w_after.highlights if b not in w_before.highlights]
        dropped = [b for b in w_before.highlights if b not in w_after.highlights]
        if new_bullets or dropped:
            lines.append(f"[work · {w_after.name}]")
            for b in new_bullets:
                lines.append(f"  + {b[:110]}{'…' if len(b) > 110 else ''}")
            for b in dropped:
                lines.append(f"  − {b[:110]}{'…' if len(b) > 110 else ''}")

    # projects
    pj_before = {p.name: p for p in before.projects}
    pj_after = {p.name: p for p in after.projects}
    added_p = [n for n in pj_after if n not in pj_before]
    dropped_p = [n for n in pj_before if n not in pj_after]
    if added_p or dropped_p:
        lines.append("[projects]")
        for n in added_p:
            lines.append(f"  + {n}")
        for n in dropped_p:
            lines.append(f"  − {n}")

    if not lines:
        return "No detectable changes."
    return "\n".join(lines)
