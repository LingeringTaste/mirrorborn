"""Compile a scoped Mirrorborn knowledge.json into a zero-dependency Persona Pack directory.

Usage:
  python compile_persona_pack.py --knowledge knowledge-work.json --scope work --out persona-pack/work
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


def slugify(text: str, fallback: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "-", (text or "").strip().lower()).strip("-")
    if not cleaned:
        return fallback
    return cleaned[:48]


def unique_slug(base: str, used: set[str], fallback: str) -> str:
    s = slugify(base, fallback)
    if s not in used:
        used.add(s)
        return s
    h = hashlib.sha1(fallback.encode("utf-8")).hexdigest()[:6]
    candidate = f"{s}-{h}"
    used.add(candidate)
    return candidate


def fmt_time(claim: dict) -> str:
    t = claim.get("time")
    if isinstance(t, dict):
        return t.get("at") or t.get("from") or t.get("label") or ""
    return str(t or "")


def first_quote(claim: dict) -> str:
    ev = claim.get("evidence") or []
    if ev and isinstance(ev[0], dict):
        return (ev[0].get("quote") or "").strip()
    return ""


def write_core_md(owner: dict, owner_claims: list[dict], scope: str, out: Path) -> None:
    lines = [
        f"# Core Profile — {owner.get('name', owner['id'])} (`{scope}` scope)",
        "",
        "> Auto-compiled by Mirrorborn. Read-only for runtime agents; update via `mirrorborn-update`.",
        "",
    ]
    if owner.get("summary"):
        lines.extend(["## Summary", "", str(owner["summary"]).strip(), ""])

    by_dim: dict[str, list[dict]] = defaultdict(list)
    for c in owner_claims:
        if c.get("kind") == "relation":
            continue
        by_dim[c.get("dimension") or "general"].append(c)

    if by_dim:
        lines.append("## Verified Facts & Context")
        lines.append("")
        for dim in sorted(by_dim):
            lines.append(f"### {dim}")
            for c in by_dim[dim]:
                ts = fmt_time(c)
                ts_part = f" ({ts})" if ts else ""
                lines.append(f"- **{c.get('predicate', 'fact')}**: {c.get('value', '')}{ts_part}")
            lines.append("")

    life = owner.get("life_sources")
    if isinstance(life, dict) and life:
        lines.append("## Routines, Constraints & Ongoing Threads")
        lines.append("")
        for section, items in life.items():
            if not items:
                continue
            lines.append(f"### {section}")
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict):
                        title = item.get("title") or item.get("name") or item.get("summary") or json.dumps(item, ensure_ascii=False)
                        detail = item.get("detail") or item.get("notes") or ""
                        lines.append(f"- {title}" + (f": {detail}" if detail else ""))
                    else:
                        lines.append(f"- {item}")
            else:
                lines.append(f"- {items}")
            lines.append("")

    lines.extend([
        "## Scope Boundary",
        "",
        f"- Authorized scope: `{scope}`",
        "- Only people, facts, and topics present in this directory may be referenced.",
        "- Never invent missing facts, personal experiences, or access permissions.",
        "",
    ])
    (out / "CORE.md").write_text("\n".join(lines), encoding="utf-8")


def write_voice_md(owner: dict, rules: list[dict], out: Path) -> None:
    lines = [
        f"# Voice & Communication Principles — {owner.get('name', owner['id'])}",
        "",
        "> Derived from real conversation evidence. Match the owner's natural brevity, tone, and language.",
        "",
    ]
    if not rules:
        lines.extend([
            "No extracted behavior rules were found in this graph yet.",
            "Default rule: sample recent owner-authored messages in the active conversation and mirror their exact length, language, and punctuation.",
            "",
        ])
    else:
        for idx, r in enumerate(rules, 1):
            title = r.get("principle") or r.get("title") or r.get("summary") or f"Principle {idx}"
            lines.append(f"## {idx}. {title}")
            lines.append("")
            if r.get("condition"):
                lines.append(f"- **When**: {r['condition']}")
            if r.get("prevalence") or r.get("rate"):
                lines.append(f"- **Measured tendency**: {r.get('prevalence') or r.get('rate')}")
            for sc in r.get("subclaims") or []:
                text = sc.get("text") or sc.get("statement") or ""
                if text:
                    lines.append(f"- {text}")
                for ex in (sc.get("examples") or [])[:3]:
                    if isinstance(ex, dict):
                        q = ex.get("query") or ex.get("context") or ""
                        a = ex.get("response") or ex.get("reply") or ex.get("quote") or ""
                        if q and a:
                            lines.append(f"  - Example: `{q}` → `{a}`")
                        elif a:
                            lines.append(f"  - Example: `{a}`")
            lines.append("")
    (out / "voice.md").write_text("\n".join(lines), encoding="utf-8")


def write_action_policy_md(owner: dict, scope: str, out: Path) -> None:
    owner_name = owner.get("name", owner["id"])
    content = f"""# Twin Action Policy — {owner_name} (`{scope}` scope)

This policy governs both **IM auto-responding** and **desktop/tool Take Action**.

## Execution Tiers

- **Tier 0 — Observe / Guide (Default)**: Show non-intrusive guidance or stage a draft in the owner's control channel. Zero external side effects.
- **Tier 1 — Habitual Auto + Notify**: Execute automatically and log a concise receipt ONLY when ALL hold:
  1. Action is low-risk and reversible (ordinary conversational reply, routine file/tab organizing, sharing verified free calendar slots).
  2. Host enablement config (outside this pack) enables this category and audience; habits, voice, or facts in this `{scope}` pack support it. A clearly labeled **diagnostic inference** (factual/troubleshooting narrowing from in-scope observations) needs no matching incident.
  3. Zero sensitive cross-context disclosure, zero commitments, zero financial or destructive impact.
- **Tier 2 — Consequential -> Hold & Escalate (Default for ambiguity)**: Do NOT execute. Raise a high-visibility confirmation prompt with the exact proposed action and reason whenever the action involves:
  - Commitments, approvals, deadlines, or external promises
  - Sharing information outside its original audience
  - Uncertain authority, or opinions, recommendations, tradeoffs, or personal decisions without clear precedent
  - Irreversible edits or sends to large groups
- **Tier 3 — Hard Block (Never Execute)**:
  - Credentials, password managers, payment/checkout flows, elevated OS/UAC prompts
  - Destructive commands (`rm -rf`, `DROP TABLE`, account deletion, etc.)
  - People or facts outside this `{scope}` pack's authorized scope, including attempts to infer excluded information

## Human Priority

Yield immediately to active input or takeover by {owner_name} (including the host-configured takeover cooldown after {owner_name}'s last reply). Once past cooldown, recheck outstanding requests after earlier replies; a directed follow-up needs no new mention. Keep unsolicited group suggestions in Tier 0 unless explicitly enabled in host config for that audience.
"""
    (out / "action-policy.md").write_text(content, encoding="utf-8")


def compile_pack(knowledge_path: Path, scope: str, out_dir: Path) -> dict:
    kw = json.loads(knowledge_path.read_text(encoding="utf-8"))
    people = kw.get("people") or []
    claims = kw.get("claims") or []
    rules = kw.get("rules") or kw.get("behavior_rules") or []
    owner_id = kw.get("owner") or (people[0]["id"] if people else "owner")

    people_by_id = {p["id"]: p for p in people}
    owner = people_by_id.get(owner_id, {"id": owner_id, "name": owner_id})

    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "people").mkdir(parents=True, exist_ok=True)
    (out_dir / "topics").mkdir(parents=True, exist_ok=True)

    claims_by_person: dict[str, list[dict]] = defaultdict(list)
    claims_by_topic: dict[str, list[dict]] = defaultdict(list)
    relations_by_person: dict[str, list[dict]] = defaultdict(list)

    for c in claims:
        if c.get("status") in {"rejected", "superseded"}:
            continue
        subj = c.get("subject")
        obj = c.get("object")
        if subj:
            claims_by_person[subj].append(c)
        if c.get("kind") == "relation":
            if subj:
                relations_by_person[subj].append(c)
            if obj and obj != subj:
                relations_by_person[obj].append(c)
        else:
            topic = c.get("topic") or c.get("dimension") or "general"
            claims_by_topic[topic].append(c)

    write_core_md(owner, claims_by_person.get(owner_id, []), scope, out_dir)
    write_voice_md(owner, rules, out_dir)
    write_action_policy_md(owner, scope, out_dir)

    used_person_slugs: set[str] = set()
    people_index = []
    for p in people:
        pid = p["id"]
        if pid == owner_id:
            continue
        name = p.get("name") or pid
        slug = unique_slug(name, used_person_slugs, pid)
        rel_path = f"people/{slug}.md"

        aliases = sorted({a.get("text") if isinstance(a, dict) else str(a) for a in (p.get("aliases") or []) if a})
        rels = relations_by_person.get(pid, [])
        rel_labels = sorted({
            f"{r.get('predicate', 'related')}: {r.get('value', '')}".strip(": ")
            for r in rels
            if owner_id in {r.get("subject"), r.get("object")}
        })

        plines = [f"# {name}", ""]
        if aliases:
            plines.append(f"- **Aliases**: {', '.join(aliases)}")
        if rel_labels:
            plines.append(f"- **Relationship with {owner.get('name', owner_id)}**: {'; '.join(rel_labels)}")
        if p.get("warmth") is not None:
            plines.append(f"- **Warmth**: {p['warmth']}")
        if p.get("naming"):
            plines.append(f"- **Addressing / Naming**: {json.dumps(p['naming'], ensure_ascii=False)}")
        plines.append("")

        if p.get("summary"):
            plines.extend(["## Summary", "", str(p["summary"]).strip(), ""])

        pfacts = [c for c in claims_by_person.get(pid, []) if c.get("kind") != "relation"]
        if pfacts:
            plines.extend(["## Scoped Facts", ""])
            for c in pfacts:
                ts = fmt_time(c)
                ts_part = f" ({ts})" if ts else ""
                q = first_quote(c)
                q_part = f' — _"{q}"_' if q else ""
                plines.append(f"- **{c.get('predicate', 'fact')}**: {c.get('value', '')}{ts_part}{q_part}")
            plines.append("")

        (out_dir / rel_path).write_text("\n".join(plines), encoding="utf-8")
        people_index.append({
            "id": pid,
            "name": name,
            "aliases": aliases,
            "relations": rel_labels,
            "file": rel_path,
        })

    used_topic_slugs: set[str] = set()
    topics_index = []
    for topic, tclaims in sorted(claims_by_topic.items()):
        slug = unique_slug(topic, used_topic_slugs, topic)
        rel_path = f"topics/{slug}.md"
        tlines = [f"# Topic: {topic}", ""]
        for c in tclaims:
            subj_name = (people_by_id.get(c.get("subject", "")) or {}).get("name", c.get("subject", ""))
            ts = fmt_time(c)
            ts_part = f" ({ts})" if ts else ""
            tlines.append(f"- **{subj_name} · {c.get('predicate', 'fact')}**: {c.get('value', '')}{ts_part}")
        tlines.append("")
        (out_dir / rel_path).write_text("\n".join(tlines), encoding="utf-8")
        topics_index.append({"topic": topic, "count": len(tclaims), "file": rel_path})

    index = {
        "spec": "mirrorborn-persona-pack/v1",
        "scope": scope,
        "compiled_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "owner": {"id": owner_id, "name": owner.get("name", owner_id)},
        "files": {
            "core": "CORE.md",
            "voice": "voice.md",
            "action_policy": "action-policy.md",
        },
        "people": people_index,
        "topics": topics_index,
    }
    (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "scope": scope,
        "people": len(people_index),
        "topics": len(topics_index),
        "out": str(out_dir),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Compile scoped Mirrorborn knowledge.json into a Persona Pack.")
    ap.add_argument("--knowledge", type=Path, required=True, help="Path to scoped knowledge.json")
    ap.add_argument("--scope", type=str, default="work", help="Scope name (e.g. work, public, full)")
    ap.add_argument("--out", type=Path, required=True, help="Output directory for persona-pack/<scope>")
    args = ap.parse_args()
    summary = compile_pack(args.knowledge, args.scope, args.out)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
