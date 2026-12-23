"""Generate and render a rich, 100% synthetic multi-circle Alex Chen example using Mirrorborn's real pipeline scripts."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PROFILE_SCRIPTS = REPO / "skills" / "mirrorborn-profile" / "scripts"
UPDATE_SCRIPTS = REPO / "skills" / "mirrorborn-update" / "scripts"


def write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def person(
    pid: str,
    name: str,
    alias: str,
    rel_type: str,
    rel_label: str,
    closeness: str,
    summary: str,
    warmth: int = 3,
    is_owner: bool = False,
    extra: dict | None = None,
) -> dict:
    obj = {
        "id": pid,
        "name": name,
        "display_name": name,
        "aliases": [{"text": alias}],
        "relation_to_owner": [] if is_owner else [{"type": rel_type, "label": rel_label}],
        "closeness": closeness,
        "merged_from": [],
        "accounts": [f"acct_{pid.lower()}" if not is_owner else "alex"],
        "is_owner": is_owner,
        "summary": summary,
        "warmth": warmth,
    }
    if extra:
        obj.update(extra)
    return obj


def rel(
    cid: str,
    subj: str,
    obj: str,
    pred: str,
    val: str,
    dim: str,
    mid: str,
    quote: str,
    added_in: str | None = None,
) -> dict:
    item = {
        "id": cid,
        "kind": "relation",
        "subject": subj,
        "object": obj,
        "predicate": pred,
        "value": val,
        "dimension": dim,
        "status": "accepted",
        "evidence": [{"message_id": mid, "quote": quote}],
    }
    if added_in:
        item["added_in"] = added_in
    return item


def fact(
    cid: str,
    subj: str,
    pred: str,
    val: str,
    dim: str,
    topic: str,
    at: str,
    mid: str,
    quote: str,
    added_in: str | None = None,
) -> dict:
    item = {
        "id": cid,
        "kind": "fact",
        "subject": subj,
        "predicate": pred,
        "value": val,
        "dimension": dim,
        "topic": topic,
        "time": {"at": at},
        "status": "accepted",
        "evidence": [{"message_id": mid, "quote": quote}],
    }
    if added_in:
        item["added_in"] = added_in
    return item


def main() -> None:
    corpus_dir = HERE / "corpus"
    corpus_dir.mkdir(parents=True, exist_ok=True)

    messages = [
        {"id": "m01", "conversation_id": "c_maya", "author_id": "acct_p_maya", "time": "2026-12-01T09:15:00Z", "type": "text", "text": "Alex, can we lock the force-directed graph physics and hover card layout before Friday?"},
        {"id": "m02", "conversation_id": "c_maya", "author_id": "alex", "time": "2026-12-01T09:17:00Z", "type": "text", "text": "Yep, keep node labels crisp and right-pane rows scannable. Send the Figma link when ready."},
        {"id": "m03", "conversation_id": "c_maya", "author_id": "acct_p_maya", "time": "2026-12-03T11:19:00Z", "type": "text", "text": "Sent! Also I'm moving my design studio to Seattle in January."},
        {"id": "m04", "conversation_id": "c_maya", "author_id": "alex", "time": "2026-12-03T11:21:00Z", "type": "text", "text": "Huge upgrade. Let's grab coffee before you fly out."},
        {"id": "m05", "conversation_id": "c_liam", "author_id": "acct_p_liam", "time": "2026-12-04T14:00:00Z", "type": "text", "text": "Zero-dep Python 3.10 stdlib build passed all 64 tests in 0.4s across Windows and macOS."},
        {"id": "m06", "conversation_id": "c_liam", "author_id": "alex", "time": "2026-12-04T14:02:00Z", "type": "text", "text": "Clean. Keep it zero-dep—no pandas, no pydantic, no heavy build chain."},
        {"id": "m07", "conversation_id": "c_eng", "author_id": "acct_p_chloe", "time": "2026-12-05T10:10:00Z", "type": "text", "text": "Wired the EN/ZH bilingual toggle, richness-scaled node radii, and modal reading cards in graph_view.html."},
        {"id": "m08", "conversation_id": "c_eng", "author_id": "alex", "time": "2026-12-05T10:14:00Z", "type": "text", "text": "Much cleaner. Clicking a selected node a second time should reset back to the owner overview."},
        {"id": "m09", "conversation_id": "c_eng", "author_id": "acct_p_marcus", "time": "2026-12-06T15:30:00Z", "type": "text", "text": "Locked Tier 3 hard blocks: password managers, checkout flows, elevated prompts, and destructive shell commands."},
        {"id": "m10", "conversation_id": "c_eng", "author_id": "alex", "time": "2026-12-06T15:33:00Z", "type": "text", "text": "Good. Make sure release_check.py fails closed on any local user paths, emails, or API keys."},
        {"id": "m11", "conversation_id": "c_eng", "author_id": "acct_p_priya", "time": "2026-12-07T13:20:00Z", "type": "text", "text": "Voice-style calibration benchmark and holdout eval harness are ready for v0.2."},
        {"id": "m12", "conversation_id": "c_eng", "author_id": "acct_p_kenji", "time": "2026-12-08T17:00:00Z", "type": "text", "text": "Verified deterministic scope compilation handles 250+ people graphs in under 120ms."},
        {"id": "m13", "conversation_id": "c_eng", "author_id": "acct_p_taro", "time": "2026-12-09T11:20:00Z", "type": "text", "text": "Tuned radial repulsion and AABB label collision solver so dense 50-node clusters stay readable."},
        {"id": "m14", "conversation_id": "c_eng", "author_id": "acct_p_claire", "time": "2026-12-09T16:45:00Z", "type": "text", "text": "Finished spec/corpus-v1.md and spec/persona-pack-v1.md with minimal copy-paste examples."},
        {"id": "m15", "conversation_id": "c_eng", "author_id": "acct_p_devon", "time": "2026-12-10T09:10:00Z", "type": "text", "text": "Added regression fixtures for nightly delta merging and superseded-claim archiving."},
        {"id": "m16", "conversation_id": "c_eng", "author_id": "acct_p_sana", "time": "2026-12-10T14:30:00Z", "type": "text", "text": "Built the compact editorial palette and pill-style +NEW / UPDATED delta badges with Maya."},
        {"id": "m17", "conversation_id": "c_launch", "author_id": "acct_p_sofia", "time": "2026-12-11T16:10:00Z", "type": "text", "text": "Are we targeting Dec 28 for the public v1 release?"},
        {"id": "m18", "conversation_id": "c_launch", "author_id": "alex", "time": "2026-12-11T16:12:00Z", "type": "text", "text": "Only if both EN and ZH synthetic graphs look great and release_check passes with zero warnings."},
        {"id": "m19", "conversation_id": "c_launch", "author_id": "acct_p_david", "time": "2026-12-12T09:40:00Z", "type": "text", "text": "Shipping as 3 orthogonal skills (profile, update, act) makes Mirrorborn trivially pluggable into any personal agent."},
        {"id": "m20", "conversation_id": "c_launch", "author_id": "alex", "time": "2026-12-12T09:42:00Z", "type": "text", "text": "Agreed. Plus a one-paste bootstrap prompt right at the top of README so any agent self-installs."},
        {"id": "m21", "conversation_id": "c_launch", "author_id": "acct_p_hannah", "time": "2026-12-12T15:05:00Z", "type": "text", "text": "Commercial licensing inbox is routed to personalcontext26@gmail.com."},
        {"id": "m22", "conversation_id": "c_launch", "author_id": "acct_p_victor", "time": "2026-12-13T10:15:00Z", "type": "text", "text": "Drafted the Launch HN and GitHub README positioning around evidence-backed digital twins."},
        {"id": "m23", "conversation_id": "c_advisors", "author_id": "acct_p_noah", "time": "2026-12-13T14:00:00Z", "type": "text", "text": "Keep personal scopes physically separated from work packs—never rely on prompt instructions alone."},
        {"id": "m24", "conversation_id": "c_advisors", "author_id": "alex", "time": "2026-12-13T14:03:00Z", "type": "text", "text": "100%. Each scope compiles to its own standalone Markdown directory."},
        {"id": "m25", "conversation_id": "c_advisors", "author_id": "acct_p_evelyn", "time": "2026-12-14T14:20:00Z", "type": "text", "text": "Graduated 4-tier autonomy (Guide -> Habitual Auto -> Hold & Escalate -> Hard Block) builds real user trust."},
        {"id": "m26", "conversation_id": "c_advisors", "author_id": "acct_p_owen", "time": "2026-12-15T15:00:00Z", "type": "text", "text": "Use PolyForm Noncommercial 1.0.0 instead of MIT if commercial deployments require prior authorization."},
        {"id": "m27", "conversation_id": "c_advisors", "author_id": "alex", "time": "2026-12-15T15:04:00Z", "type": "text", "text": "Good catch—switched LICENSE to PolyForm-Noncommercial-1.0.0."},
        {"id": "m28", "conversation_id": "c_advisors", "author_id": "acct_p_raj", "time": "2026-12-15T18:30:00Z", "type": "text", "text": "Treating claims as append-only evidence records with time validity avoids silent profile drift."},
        {"id": "m29", "conversation_id": "c_advisors", "author_id": "acct_p_ingrid", "time": "2026-12-16T09:00:00Z", "type": "text", "text": "Sampling 5-8 recent owner messages before drafting beats static adjectives for matching real tone."},
        {"id": "m30", "conversation_id": "c_partners", "author_id": "acct_p_aria", "time": "2026-12-16T18:10:00Z", "type": "text", "text": "Today AI can mount persona-pack/work/ directly as a read-only Markdown folder."},
        {"id": "m31", "conversation_id": "c_partners", "author_id": "acct_p_mateo", "time": "2026-12-17T12:00:00Z", "type": "text", "text": "Tested mirrorborn-act in Tier 0 draft mode across Slack and Telegram with zero bot boilerplate."},
        {"id": "m32", "conversation_id": "c_partners", "author_id": "acct_p_zara", "time": "2026-12-17T15:50:00Z", "type": "text", "text": "Our platform team wants a commercial license quote once v1 is public."},
        {"id": "m33", "conversation_id": "c_partners", "author_id": "acct_p_lucas", "time": "2026-12-18T08:30:00Z", "type": "text", "text": "Muse agent successfully consumed CORE.md + people/*.md on first mount."},
        {"id": "m34", "conversation_id": "c_partners", "author_id": "acct_p_amara", "time": "2026-12-18T11:20:00Z", "type": "text", "text": "Distinct personal agent wired nightly mirrorborn-update into its native cron scheduler."},
        {"id": "m35", "conversation_id": "c_partners", "author_id": "acct_p_diego", "time": "2026-12-18T14:40:00Z", "type": "text", "text": "OpenClaw gateway adapter reads action-policy.md directly to enforce Tier 2 confirmation pings."},
        {"id": "m36", "conversation_id": "c_oss", "author_id": "acct_p_kai", "time": "2026-12-18T16:40:00Z", "type": "text", "text": "Love the Agent-as-Adapter Phase 0 idea—no brittle platform-specific exporters."},
        {"id": "m37", "conversation_id": "c_oss", "author_id": "acct_p_nina", "time": "2026-12-19T11:15:00Z", "type": "text", "text": "Tested the one-paste bootstrap prompt in Claude Code and Codex—worked on first try."},
        {"id": "m38", "conversation_id": "c_oss", "author_id": "acct_p_tomas", "time": "2026-12-19T14:10:00Z", "type": "text", "text": "Contributed a Phase 0 ingestion recipe for Obsidian vaults + Markdown meeting notes."},
        {"id": "m39", "conversation_id": "c_oss", "author_id": "acct_p_yuki", "time": "2026-12-19T16:25:00Z", "type": "text", "text": "Reviewed CJK typography and bilingual label wrapping across Safari, Chrome, and Edge."},
        {"id": "m40", "conversation_id": "c_friends", "author_id": "acct_p_daniel", "time": "2026-12-19T19:00:00Z", "type": "text", "text": "Tried the graph viewer on my own notes—finally a personal memory I can actually inspect and audit."},
        {"id": "m41", "conversation_id": "c_sam", "author_id": "acct_p_sam", "time": "2026-12-19T20:30:00Z", "type": "text", "text": "Mom asked if you're flying home for New Year's dinner."},
        {"id": "m42", "conversation_id": "c_sam", "author_id": "alex", "time": "2026-12-19T20:32:00Z", "type": "text", "text": "Booked the Dec 30 evening flight already, don't worry."},
        {"id": "m43", "conversation_id": "c_ryan", "author_id": "acct_p_ryan", "time": "2026-12-20T19:00:00Z", "type": "text", "text": "Ski trip in Tahoe still on for mid-January?"},
        # Delta D20261221 messages
        {"id": "m44", "conversation_id": "c_launch", "author_id": "acct_p_elena", "time": "2026-12-21T08:40:00Z", "type": "text", "text": "Hi Alex! Joining from DevRel to produce the 60-second interactive graph & Persona Pack walkthrough."},
        {"id": "m45", "conversation_id": "c_launch", "author_id": "alex", "time": "2026-12-21T08:43:00Z", "type": "text", "text": "Welcome Elena! Let's highlight the multi-circle force graph and nightly delta diff view first."},
        {"id": "m46", "conversation_id": "c_maya", "author_id": "acct_p_maya", "time": "2026-12-21T09:10:00Z", "type": "text", "text": "Polished emerald (+NEW) and amber (UPDATED) delta pill badges and high-DPI README screenshots."},
        {"id": "m47", "conversation_id": "c_maya", "author_id": "alex", "time": "2026-12-21T09:12:00Z", "type": "text", "text": "Love it, ship that directly."},
        {"id": "m48", "conversation_id": "c_partners", "author_id": "acct_p_ethan", "time": "2026-12-21T09:30:00Z", "type": "text", "text": "Benchmarking Mirrorborn Persona Pack with local Ollama models on an RTX 5090 workstation."},
        {"id": "m49", "conversation_id": "c_oss", "author_id": "acct_p_ben", "time": "2026-12-21T09:45:00Z", "type": "text", "text": "Saw the dense 50-node multi-circle graph preview—huge leap over opaque vector stores."},
        {"id": "m50", "conversation_id": "c_eng", "author_id": "acct_p_liam", "time": "2026-12-21T10:00:00Z", "type": "text", "text": "Added Windows UTF-8 test coverage for compile_persona_pack.py and render_delta_graph_view.py."},
        {"id": "m51", "conversation_id": "c_partners", "author_id": "acct_p_nadia", "time": "2026-12-21T10:15:00Z", "type": "text", "text": "Planning a macOS voice+screen desktop agent prototype for Mirrorborn v1.1."},
        {"id": "m52", "conversation_id": "c_oss", "author_id": "acct_p_oscar", "time": "2026-12-21T10:25:00Z", "type": "text", "text": "Submitted a GitHub Actions workflow template for publishing interactive graphs on GitHub Pages."},
        {"id": "m53", "conversation_id": "c_advisors", "author_id": "acct_p_helena", "time": "2026-12-21T10:40:00Z", "type": "text", "text": "Published a review note praising Mirrorborn's physical scope isolation as a practical privacy pattern."},
    ]
    (corpus_dir / "messages.jsonl").write_text(
        "\n".join(json.dumps(m, ensure_ascii=False) for m in messages) + "\n",
        encoding="utf-8",
    )

    people_list = [
        # Owner
        person(
            "P_ALEX", "Alex Chen", "Alex", "", "", "owner",
            "Founder & tech lead building Mirrorborn. Prefers zero-dependency Python stdlib tooling, crisp 1–2 line replies, visual evidence-backed memory, and strict physical isolation between work and personal scopes.",
            warmth=4, is_owner=True, extra={
                "life_sources": {
                    "routines": [
                        {"id": "rt1", "title": "Deep work mornings (09:00–11:30)", "summary": "Protects mornings for architecture and coding; prefers async text over ad-hoc calls.", "evidence": [{"message_id": "m02", "quote": "Send the Figma link when ready."}]},
                        {"id": "rt2", "title": "Nightly delta-diff review", "summary": "Scans delta-view-work.html before wrapping up each evening to audit newly extracted people and facts.", "evidence": [{"message_id": "m46", "quote": "Polished emerald (+NEW) and amber (UPDATED) delta pill badges"}]},
                        {"id": "rt3", "title": "Weekly partner office hours (Thu)", "summary": "Syncs with Today AI, Muse, Distinct, and OpenClaw maintainers on Persona Pack portability.", "evidence": [{"message_id": "m30", "quote": "Today AI can mount persona-pack/work/ directly"}]},
                        {"id": "rt4", "title": "Friday zero-dep hygiene check", "summary": "Runs release_check.py and stdlib unit tests before cutting any milestone tag.", "evidence": [{"message_id": "m10", "quote": "Make sure release_check.py fails closed"}]},
                    ],
                    "threads": [
                        {"id": "th1", "title": "Mirrorborn v1.0 public launch", "summary": "Shipping 3 orthogonal skills, EN/ZH interactive force-directed graphs, and one-paste self-install prompt.", "evidence": [{"message_id": "m18", "quote": "Only if both EN and ZH synthetic graphs look great and release_check passes"}]},
                        {"id": "th2", "title": "Interactive Walkthrough & Screenshots", "summary": "Producing 60-second graph & Persona Pack walkthrough with Elena Park and Maya Lin.", "evidence": [{"message_id": "m45", "quote": "Let's highlight the multi-circle force graph and nightly delta diff view first."}]},
                        {"id": "th3", "title": "Multi-Agent Ecosystem Portability", "summary": "Validating zero-code Markdown mounting across Today AI, Muse, Distinct, Claude Code, and Codex.", "evidence": [{"message_id": "m33", "quote": "Muse agent successfully consumed CORE.md + people/*.md on first mount."}]},
                        {"id": "th4", "title": "v1.1 macOS Desktop Agent Practice", "summary": "Exploring voice+screen macOS runtimes wired to action-policy.md after v1 ships.", "evidence": [{"message_id": "m51", "quote": "Planning a macOS voice+screen desktop agent prototype for Mirrorborn v1.1."}]},
                    ],
                    "commitments": [
                        {"id": "cm1", "title": "Commercial licensing inquiries", "summary": "Route commercial inquiries (e.g. Zara Ahmed) through personalcontext26@gmail.com under PolyForm Noncommercial 1.0.0.", "evidence": [{"message_id": "m21", "quote": "Commercial licensing inbox is routed to personalcontext26@gmail.com."}]},
                        {"id": "cm2", "title": "v0.2 Holdout Eval Release", "summary": "Publish voice-calibration and incremental merge benchmark suite with Priya Nair after v1 lands.", "evidence": [{"message_id": "m11", "quote": "Voice-style calibration benchmark and holdout eval harness are ready for v0.2."}]},
                        {"id": "cm3", "title": "Seattle farewell coffee with Maya", "summary": "Grab coffee before Maya moves her design studio to Seattle in January.", "evidence": [{"message_id": "m04", "quote": "Let's grab coffee before you fly out."}]},
                    ],
                }
            },
        ),
        # Circle 1: Core Engineering & Design (12 people)
        person("P_MAYA", "Maya Lin", "Maya", "colleague", "Design Lead", "close", "Design lead owning the interactive graph view, editorial palette, bilingual UI, and delta-diff visual system.", warmth=4),
        person("P_LIAM", "Liam Patel", "Liam", "colleague", "Infra Lead", "close", "Infra engineer maintaining zero-dependency Python stdlib scripts, UTF-8 compatibility, and cross-platform tests.", warmth=4),
        person("P_CHLOE", "Chloe Wu", "Chloe", "colleague", "Frontend Engineer", "close", "Frontend engineer building graph_view.html interactions, modal cards, and instant EN/ZH i18n.", warmth=4),
        person("P_MARCUS", "Marcus Reed", "Marcus", "colleague", "Security Engineer", "close", "Security engineer owning Tier 3 hard blocks, threat modeling, and release_check.py privacy gates.", warmth=3),
        person("P_PRIYA", "Priya Nair", "Priya", "colleague", "Eval Lead", "regular", "Evaluation engineer leading voice-calibration metrics and the v0.2 holdout benchmark suite.", warmth=3),
        person("P_KENJI", "Kenji Sato", "Kenji", "colleague", "Compiler Engineer", "regular", "Systems engineer optimizing scope projection and Persona Pack compilation for 250+ node graphs.", warmth=3),
        person("P_TARO", "Taro Watanabe", "Taro", "colleague", "Graph Physics", "regular", "Visualization engineer tuning force-directed physics, radial clustering, and AABB label de-overlap.", warmth=4),
        person("P_CLAIRE", "Claire Dupont", "Claire", "colleague", "Docs & Specs", "regular", "Technical writer authoring corpus-v1, persona-pack-v1, and action-policy-v1 specifications.", warmth=4),
        person("P_DEVON", "Devon Brooks", "Devon", "colleague", "QA Automation", "regular", "Quality engineer building regression fixtures for nightly delta merging and claim superseding.", warmth=3),
        person("P_SANA", "Sana Al-Mansoor", "Sana", "colleague", "Visual Designer", "regular", "Visual designer crafting editorial typography, badge palettes, and high-DPI showcase assets.", warmth=4),
        person("P_GABE", "Gabe Morales", "Gabe", "colleague", "CLI Tooling", "regular", "Developer-experience engineer refining one-step render commands and zero-install workflows.", warmth=3),
        person("P_ELENA", "Elena Park", "Elena", "colleague", "DevRel Lead", "regular", "DevRel lead producing the 60-second interactive graph & Persona Pack launch walkthrough.", warmth=4),

        # Circle 2: Leadership & Product (5 people)
        person("P_SOFIA", "Sofia Gomez", "Sofia", "leadership", "Product Manager", "close", "Product manager coordinating v1 launch milestones, partner pilots, and scope priorities.", warmth=3),
        person("P_DAVID", "David Brooks", "David", "leadership", "Co-founder", "close", "Co-founder championing the 3 orthogonal skills architecture and open-ecosystem strategy.", warmth=4),
        person("P_HANNAH", "Hannah Cho", "Hannah", "leadership", "Head of Ops", "regular", "Operations lead managing commercial licensing workflow and community logistics.", warmth=3),
        person("P_VICTOR", "Victor Novak", "Victor", "leadership", "Growth & Comms", "regular", "Head of developer marketing crafting Launch HN positioning and README storytelling.", warmth=3),
        person("P_RACHEL", "Rachel Stern", "Rachel", "leadership", "Partnerships", "regular", "Ecosystem partnerships lead coordinating personal-agent runtime integrations.", warmth=3),

        # Circle 3: Ecosystem & Platform Partners (10 people)
        person("P_ARIA", "Aria Rossi", "Aria", "collaborator", "Today AI Partner", "close", "Ecosystem lead integrating Mirrorborn Persona Packs into Today AI as read-only Markdown.", warmth=4),
        person("P_LUCAS", "Lucas Meyer", "Lucas", "collaborator", "Muse Runtime", "regular", "Core engineer at Muse validating CORE.md and people/*.md persona mounting.", warmth=4),
        person("P_AMARA", "Amara Okafor", "Amara", "collaborator", "Distinct Agent", "regular", "Runtime architect wiring nightly mirrorborn-update into Distinct's native cron scheduler.", warmth=3),
        person("P_DIEGO", "Diego Alvarez", "Diego", "collaborator", "OpenClaw Core", "regular", "Maintainer building OpenClaw's Tier 2 confirmation bridge for action-policy.md.", warmth=4),
        person("P_MATEO", "Mateo Silva", "Mateo", "collaborator", "IM Design Partner", "regular", "Early design partner testing mirrorborn-act drafts across Slack and Telegram.", warmth=3),
        person("P_ZARA", "Zara Ahmed", "Zara", "collaborator", "Enterprise Pilot", "regular", "Enterprise engineering director evaluating commercial licensing for internal teams.", warmth=2),
        person("P_ETHAN", "Ethan Cole", "Ethan", "collaborator", "Local LLM Partner", "regular", "Hardware & local model partner benchmarking Ollama + Persona Pack latency on RTX 5090.", warmth=3),
        person("P_NADIA", "Nadia Benali", "Nadia", "collaborator", "macOS Agent Lead", "regular", "Exploring macOS voice+screen desktop agent integration for Mirrorborn v1.1.", warmth=4),
        person("P_SORA", "Sora Takahashi", "Sora", "collaborator", "Calendar Bridge", "regular", "Indie builder connecting verified free-slot calendar lookups for Tier 1 scheduling replies.", warmth=3),
        person("P_EMIL", "Emil Lindqvist", "Emil", "collaborator", "Notion Adapter", "regular", "Partner testing Phase 0 dynamic ingestion over Notion workspaces and meeting transcripts.", warmth=3),

        # Circle 4: Research & Advisory (6 people)
        person("P_NOAH", "Noah Kim", "Noah", "advisor", "Privacy Advisor", "close", "Security & privacy advisor championing physical per-scope directory isolation.", warmth=3),
        person("P_EVELYN", "Dr. Evelyn Park", "Evelyn", "advisor", "HCI Researcher", "regular", "HCI professor researching graduated autonomy and human-in-the-loop twin trust.", warmth=3),
        person("P_OWEN", "Owen Grant", "Owen", "advisor", "OSS Legal Advisor", "regular", "Open-source licensing advisor who recommended PolyForm Noncommercial 1.0.0.", warmth=3),
        person("P_RAJ", "Prof. Raj Mehta", "Raj", "advisor", "KG Systems", "regular", "Knowledge-graph researcher advising on append-only evidence provenance and temporal claims.", warmth=3),
        person("P_INGRID", "Ingrid Solberg", "Ingrid", "advisor", "Voice Modeling", "regular", "Computational linguist advising on few-shot self-message sampling for tone fidelity.", warmth=4),
        person("P_HELENA", "Dr. Helena Vance", "Helena", "advisor", "AI Safety Policy", "regular", "AI governance researcher reviewing physical scope isolation as a practical privacy pattern.", warmth=3),

        # Circle 5: Open-Source Community (10 people)
        person("P_KAI", "Kai Zhang", "Kai", "community", "OSS Maintainer", "close", "Open-source maintainer reviewing Mirrorborn's Agent-as-Adapter Phase 0 design.", warmth=4),
        person("P_NINA", "Nina Kowalski", "Nina", "community", "Skills Author", "close", "Agent skills author validating the one-paste bootstrap prompt in Claude Code & Codex.", warmth=4),
        person("P_TOMAS", "Tomas Herrera", "Tomas", "community", "Obsidian Author", "regular", "PKM community author contributing an Obsidian vault ingestion guide for Phase 0.", warmth=4),
        person("P_YUKI", "Yuki Tanaka", "Yuki", "community", "i18n Reviewer", "regular", "Bilingual UX contributor auditing CJK typography and graph label wrapping.", warmth=4),
        person("P_OSCAR", "Oscar Lind", "Oscar", "community", "CI Contributor", "regular", "OSS contributor submitting a GitHub Pages publishing template for interactive graphs.", warmth=3),
        person("P_FATIMA", "Fatima Zahra", "Fatima", "community", "Rust Enthusiast", "regular", "Community member prototyping fast local corpus indexing benchmarks.", warmth=3),
        person("P_LEO", "Leo Rossi", "Leo", "community", "Prompt Engineer", "regular", "Contributor refining Tier 2 escalation alert templates for mobile push clarity.", warmth=3),
        person("P_MEILING", "Mei-Ling Zhou", "Mei-Ling", "community", "Graph Viz Fan", "regular", "Data-viz enthusiast suggesting warm-tone cluster palettes and zoom-to-fit shortcuts.", warmth=4),
        person("P_SAMIR", "Samir Haddad", "Samir", "community", "Self-Hoster", "regular", "Privacy-first self-hoster testing completely offline HTML graph rendering.", warmth=3),
        person("P_CLARA", "Clara Jensen", "Clara", "community", "Podcast Host", "regular", "Developer-tools podcast host interested in an episode on inspectable digital twins.", warmth=4),

        # Circle 6: Industry Friends & Alumni (5 people)
        person("P_BEN", "Ben Foster", "Ben", "friend", "Former Teammate", "regular", "Former engineering teammate giving candid UX feedback on the 50-node graph preview.", warmth=4),
        person("P_DANIEL", "Daniel Cho", "Daniel", "friend", "Alumni Founder", "regular", "Startup founder friend testing Mirrorborn on his own founder notes and advisor threads.", warmth=4),
        person("P_HANNA", "Hanna Berg", "Hanna", "friend", "Design Friend", "regular", "Product designer friend who reviewed the compact right-hand inspector typography.", warmth=4),
        person("P_KEVIN", "Kevin O'Brien", "Kevin", "friend", "Angel Peer", "regular", "Technical angel investor sharing candid feedback on open-source vs commercial licensing.", warmth=3),
        person("P_MINA", "Mina Park", "Mina", "friend", "Staff Eng Peer", "regular", "Staff engineer peer comparing Mirrorborn's Markdown packs against RAG vector memory.", warmth=4),

        # Private Circle (4 people — physically dropped in scope-work.json!)
        person("P_SAM", "Sam Chen", "Sam", "family", "Younger Brother", "inner", "Alex's younger brother (private family circle).", warmth=5),
        person("P_MEI", "Mei Chen", "Mom", "family", "Mother", "inner", "Alex's mother (private family circle).", warmth=5),
        person("P_RYAN", "Ryan Park", "Ryan", "friend", "College Roommate", "close", "College roommate planning January Tahoe ski trip (private circle).", warmth=5),
        person("P_JESS", "Jess Miller", "Jess", "friend", "Climbing Partner", "close", "Weekend bouldering partner in San Francisco (private circle).", warmth=4),
    ]

    accounts = {
        p["accounts"][0]: {
            "nick": p["name"],
            "remark": p["name"],
            "alias": p["aliases"][0]["text"].lower(),
        }
        for p in people_list
    }
    directory = {
        "owner": "alex",
        "conversations": {
            "c_maya": {"id": "c_maya", "title": "Maya Lin", "kind": "direct", "messages": 6, "owner_messages": 3, "first": "2026-12-01T09:15:00Z", "last": "2026-12-21T09:12:00Z", "members": ["alex", "acct_p_maya"]},
            "c_liam": {"id": "c_liam", "title": "Liam Patel", "kind": "direct", "messages": 2, "owner_messages": 1, "first": "2026-12-04T14:00:00Z", "last": "2026-12-04T14:02:00Z", "members": ["alex", "acct_p_liam"]},
            "c_eng": {"id": "c_eng", "title": "Mirrorborn Core Eng", "kind": "group", "messages": 11, "owner_messages": 2, "first": "2026-12-05T10:10:00Z", "last": "2026-12-21T10:00:00Z", "members": ["alex", "acct_p_liam", "acct_p_chloe", "acct_p_marcus", "acct_p_priya", "acct_p_kenji", "acct_p_taro", "acct_p_claire", "acct_p_devon", "acct_p_sana", "acct_p_gabe"]},
            "c_launch": {"id": "c_launch", "title": "Mirrorborn Launch", "kind": "group", "messages": 8, "owner_messages": 3, "first": "2026-12-11T16:10:00Z", "last": "2026-12-21T08:43:00Z", "members": ["alex", "acct_p_sofia", "acct_p_david", "acct_p_hannah", "acct_p_victor", "acct_p_rachel", "acct_p_maya", "acct_p_elena"]},
            "c_advisors": {"id": "c_advisors", "title": "Advisory Council", "kind": "group", "messages": 8, "owner_messages": 2, "first": "2026-12-13T14:00:00Z", "last": "2026-12-21T10:40:00Z", "members": ["alex", "acct_p_noah", "acct_p_evelyn", "acct_p_owen", "acct_p_raj", "acct_p_ingrid", "acct_p_helena"]},
            "c_partners": {"id": "c_partners", "title": "Ecosystem Partners", "kind": "group", "messages": 8, "owner_messages": 0, "first": "2026-12-16T18:10:00Z", "last": "2026-12-21T10:15:00Z", "members": ["alex", "acct_p_aria", "acct_p_lucas", "acct_p_amara", "acct_p_diego", "acct_p_mateo", "acct_p_zara", "acct_p_ethan", "acct_p_nadia", "acct_p_sora", "acct_p_emil"]},
            "c_oss": {"id": "c_oss", "title": "OSS Community", "kind": "group", "messages": 6, "owner_messages": 0, "first": "2026-12-18T16:40:00Z", "last": "2026-12-21T10:25:00Z", "members": ["alex", "acct_p_kai", "acct_p_nina", "acct_p_tomas", "acct_p_yuki", "acct_p_oscar", "acct_p_fatima", "acct_p_leo", "acct_p_meiling", "acct_p_samir", "acct_p_clara", "acct_p_ben"]},
            "c_friends": {"id": "c_friends", "title": "Founder & Alumni Peers", "kind": "group", "messages": 1, "owner_messages": 0, "first": "2026-12-19T19:00:00Z", "last": "2026-12-19T19:00:00Z", "members": ["alex", "acct_p_daniel", "acct_p_hanna", "acct_p_kevin", "acct_p_mina"]},
            "c_sam": {"id": "c_sam", "title": "Sam Chen", "kind": "direct", "messages": 2, "owner_messages": 1, "first": "2026-12-19T20:30:00Z", "last": "2026-12-19T20:32:00Z", "members": ["alex", "acct_p_sam"]},
            "c_ryan": {"id": "c_ryan", "title": "Ryan Park", "kind": "direct", "messages": 1, "owner_messages": 0, "first": "2026-12-20T19:00:00Z", "last": "2026-12-20T19:00:00Z", "members": ["alex", "acct_p_ryan"]},
        },
        "accounts": accounts,
    }
    write_json(corpus_dir / "directory.json", directory)
    write_json(corpus_dir / "manifest.json", {
        "adapter": "synthetic-example-v3",
        "created_at": "2026-12-21T10:50:00Z",
        "window": {"start": "2026-12-01T00:00:00Z", "end": "2026-12-21T10:50:00Z"},
        "counts": {"conversations": 10, "messages": len(messages), "owner_messages": 12},
        "notes": "Rich 100% synthetic multi-circle example corpus (50+ people) for Mirrorborn.",
    })

    claims: list[dict] = [
        # --- Owner -> Direct Circle Relations (Core + Leadership + Partners + Advisors + Community + Friends) ---
        rel("R01", "P_ALEX", "P_MAYA", "colleague", "Design Lead on Mirrorborn", "work", "m01", "lock the force-directed graph physics and hover card layout"),
        rel("R02", "P_ALEX", "P_LIAM", "colleague", "Infra & Python Stdlib Lead", "work", "m05", "Zero-dep Python 3.10 stdlib build passed all 64 tests"),
        rel("R03", "P_ALEX", "P_CHLOE", "colleague", "Frontend & Graph UI Engineer", "work", "m07", "Wired the EN/ZH bilingual toggle"),
        rel("R04", "P_ALEX", "P_MARCUS", "colleague", "Security & Privacy Engineer", "work", "m09", "Locked Tier 3 hard blocks"),
        rel("R05", "P_ALEX", "P_PRIYA", "colleague", "Eval & Voice Calibration Lead", "work", "m11", "Voice-style calibration benchmark"),
        rel("R06", "P_ALEX", "P_KENJI", "colleague", "Persona Pack Compiler Engineer", "work", "m12", "deterministic scope compilation handles 250+ people graphs"),
        rel("R07", "P_ALEX", "P_TARO", "colleague", "Graph Physics & Layout Engineer", "work", "m13", "Tuned radial repulsion and AABB label collision solver"),
        rel("R08", "P_ALEX", "P_CLAIRE", "colleague", "Spec & Documentation Lead", "work", "m14", "Finished spec/corpus-v1.md and spec/persona-pack-v1.md"),
        rel("R09", "P_ALEX", "P_SOFIA", "leadership", "Product Manager", "work", "m17", "Are we targeting Dec 28 for the public v1 release?"),
        rel("R10", "P_ALEX", "P_DAVID", "leadership", "Co-founder", "work", "m19", "Shipping as 3 orthogonal skills"),
        rel("R11", "P_ALEX", "P_HANNAH", "leadership", "Head of Operations", "work", "m21", "Commercial licensing inbox is routed to personalcontext26@gmail.com."),
        rel("R12", "P_ALEX", "P_VICTOR", "leadership", "Head of Growth & Comms", "work", "m22", "Drafted the Launch HN and GitHub README positioning"),
        rel("R13", "P_ALEX", "P_RACHEL", "leadership", "Ecosystem Partnerships Lead", "work", "m30", "Today AI can mount persona-pack/work/ directly"),
        rel("R14", "P_ALEX", "P_NOAH", "advisor", "Privacy & Security Advisor", "work", "m23", "Keep personal scopes physically separated from work packs"),
        rel("R15", "P_ALEX", "P_EVELYN", "advisor", "HCI Research Advisor", "work", "m25", "Graduated 4-tier autonomy builds real user trust"),
        rel("R16", "P_ALEX", "P_OWEN", "advisor", "OSS Legal Advisor", "work", "m26", "Use PolyForm Noncommercial 1.0.0 instead of MIT"),
        rel("R17", "P_ALEX", "P_RAJ", "advisor", "Knowledge Graph Advisor", "work", "m28", "Treating claims as append-only evidence records"),
        rel("R18", "P_ALEX", "P_INGRID", "advisor", "Voice & Style Advisor", "work", "m29", "Sampling 5-8 recent owner messages before drafting"),
        rel("R19", "P_ALEX", "P_ARIA", "collaborator", "Today AI Ecosystem Lead", "work", "m30", "Today AI can mount persona-pack/work/ directly"),
        rel("R20", "P_ALEX", "P_LUCAS", "collaborator", "Muse Runtime Engineer", "work", "m33", "Muse agent successfully consumed CORE.md + people/*.md"),
        rel("R21", "P_ALEX", "P_AMARA", "collaborator", "Distinct Agent Architect", "work", "m34", "Distinct personal agent wired nightly mirrorborn-update"),
        rel("R22", "P_ALEX", "P_DIEGO", "collaborator", "OpenClaw Core Maintainer", "work", "m35", "OpenClaw gateway adapter reads action-policy.md directly"),
        rel("R23", "P_ALEX", "P_MATEO", "collaborator", "IM Design Partner", "work", "m31", "Tested mirrorborn-act in Tier 0 draft mode across Slack and Telegram"),
        rel("R24", "P_ALEX", "P_ZARA", "collaborator", "Enterprise Pilot Lead", "work", "m32", "wants a commercial license quote once v1 is public"),
        rel("R25", "P_ALEX", "P_KAI", "community", "OSS Maintainer", "community", "m36", "Love the Agent-as-Adapter Phase 0 idea"),
        rel("R26", "P_ALEX", "P_NINA", "community", "Agent Skills Author", "community", "m37", "Tested the one-paste bootstrap prompt in Claude Code and Codex"),
        rel("R27", "P_ALEX", "P_TOMAS", "community", "Obsidian PKM Contributor", "community", "m38", "Phase 0 ingestion recipe for Obsidian vaults"),
        rel("R28", "P_ALEX", "P_DANIEL", "friend", "Alumni Founder Peer", "community", "m40", "Tried the graph viewer on my own notes"),
        rel("R29", "P_ALEX", "P_KEVIN", "friend", "Technical Angel Peer", "community", "m26", "PolyForm Noncommercial 1.0.0"),
        rel("R30", "P_ALEX", "P_MINA", "friend", "Staff Engineer Peer", "community", "m40", "finally a personal memory I can actually inspect"),
        # Private family/friend relations (dropped by scope-work.json)
        rel("R31", "P_ALEX", "P_SAM", "family", "Younger brother", "family", "m41", "Mom asked if you're flying home for New Year's dinner."),
        rel("R32", "P_ALEX", "P_MEI", "family", "Mother", "family", "m41", "Mom asked if you're flying home"),
        rel("R33", "P_ALEX", "P_RYAN", "friend", "College roommate", "personal", "m43", "Ski trip in Tahoe still on for mid-January?"),
        rel("R34", "P_ALEX", "P_JESS", "friend", "Weekend climbing partner", "personal", "m43", "private circle"),
        rel("R35", "P_SAM", "P_MEI", "family", "Mother and son", "family", "m41", "Mom asked if you're flying home"),

        # --- Rich Intra-Circle & Cross-Circle Edges (Creating Multi-Hop Organic Clusters!) ---
        # Core Eng & Design cluster
        rel("R36", "P_MAYA", "P_CHLOE", "collaborates_with", "Pair on graph_view.html & modal cards", "work", "m07", "modal reading cards in graph_view.html"),
        rel("R37", "P_MAYA", "P_TARO", "collaborates_with", "Co-tune force physics & label readability", "work", "m13", "dense 50-node clusters stay readable"),
        rel("R38", "P_MAYA", "P_SANA", "mentors", "Co-design editorial palette & delta pills", "work", "m16", "editorial palette and pill-style +NEW / UPDATED delta badges"),
        rel("R39", "P_CHLOE", "P_TARO", "collaborates_with", "Canvas hit-testing & force-layout sync", "work", "m13", "radial repulsion and AABB label collision solver"),
        rel("R40", "P_CHLOE", "P_SANA", "collaborates_with", "CSS tokens & high-contrast typography", "work", "m16", "compact editorial palette"),
        rel("R41", "P_LIAM", "P_MARCUS", "collaborates_with", "Co-own CI & release_check.py privacy gates", "work", "m10", "release_check.py fails closed"),
        rel("R42", "P_LIAM", "P_KENJI", "collaborates_with", "Zero-dep compiler performance & UTF-8", "work", "m12", "deterministic scope compilation handles 250+ people graphs"),
        rel("R43", "P_LIAM", "P_DEVON", "collaborates_with", "Automated regression fixtures for delta merges", "work", "m15", "regression fixtures for nightly delta merging"),
        rel("R44", "P_LIAM", "P_GABE", "collaborates_with", "One-step CLI rendering ergonomics", "work", "m05", "Zero-dep Python 3.10 stdlib build"),
        rel("R45", "P_KENJI", "P_DEVON", "collaborates_with", "Incremental claim-superseding test suite", "work", "m15", "superseded-claim archiving"),
        rel("R46", "P_KENJI", "P_PRIYA", "collaborates_with", "Shared corpus schema for v0.2 evals", "work", "m11", "holdout eval harness"),
        rel("R47", "P_CLAIRE", "P_GABE", "collaborates_with", "Copy-paste CLI walkthroughs in specs", "work", "m14", "minimal copy-paste examples"),
        rel("R48", "P_CLAIRE", "P_MARCUS", "collaborates_with", "Documenting Tier 0–3 safety policy rules", "work", "m09", "Locked Tier 3 hard blocks"),
        rel("R49", "P_MAYA", "P_HANNA", "friend", "Design critique exchange on right-pane hierarchy", "community", "m02", "keep node labels crisp and right-pane rows scannable"),

        # Leadership & Product cluster
        rel("R50", "P_SOFIA", "P_DAVID", "collaborates_with", "v1 launch scope & modular skill strategy", "work", "m19", "Shipping as 3 orthogonal skills"),
        rel("R51", "P_SOFIA", "P_VICTOR", "collaborates_with", "Launch HN & README narrative alignment", "work", "m22", "Launch HN and GitHub README positioning"),
        rel("R52", "P_SOFIA", "P_RACHEL", "collaborates_with", "Design-partner rollout schedule", "work", "m17", "public v1 release"),
        rel("R53", "P_HANNAH", "P_OWEN", "advised_by", "PolyForm Noncommercial & commercial terms", "work", "m26", "PolyForm Noncommercial 1.0.0"),
        rel("R54", "P_HANNAH", "P_ZARA", "coordinates", "Enterprise commercial license inquiry", "work", "m32", "commercial license quote"),
        rel("R55", "P_RACHEL", "P_ARIA", "coordinates", "Today AI Persona Pack onboarding", "work", "m30", "Today AI can mount persona-pack/work/"),
        rel("R56", "P_RACHEL", "P_LUCAS", "coordinates", "Muse runtime compatibility verification", "work", "m33", "Muse agent successfully consumed CORE.md"),
        rel("R57", "P_RACHEL", "P_AMARA", "coordinates", "Distinct nightly scheduler pilot", "work", "m34", "Distinct personal agent wired nightly mirrorborn-update"),
        rel("R58", "P_VICTOR", "P_CLARA", "coordinates", "Developer-tools podcast interview booking", "community", "m22", "evidence-backed digital twins"),

        # Ecosystem Partner cluster (including 2-hop connections!)
        rel("R59", "P_ARIA", "P_LUCAS", "ecosystem_peers", "Shared Markdown Persona Pack spec feedback", "work", "m33", "consumed CORE.md + people/*.md"),
        rel("R60", "P_DIEGO", "P_MATEO", "collaborates_with", "Slack/Telegram Tier 0 & Tier 2 routing tests", "work", "m35", "enforce Tier 2 confirmation pings"),
        rel("R61", "P_AMARA", "P_SORA", "collaborates_with", "Calendar free-slot lookup for Tier 1 replies", "work", "m34", "native cron scheduler"),
        rel("R62", "P_ARIA", "P_EMIL", "collaborates_with", "Notion workspace Phase 0 ingestion pilot", "work", "m30", "read-only Markdown folder"),
        rel("R63", "P_DIEGO", "P_MARCUS", "collaborates_with", "Aligning OpenClaw safety hooks with Tier 3", "work", "m35", "reads action-policy.md directly"),

        # Research & Advisory cluster
        rel("R64", "P_MARCUS", "P_NOAH", "advised_by", "Physical scope isolation threat model", "work", "m23", "physically separated from work packs"),
        rel("R65", "P_MAYA", "P_EVELYN", "advised_by", "Graduated autonomy & inspectable UI trust", "work", "m25", "Graduated 4-tier autonomy"),
        rel("R66", "P_KENJI", "P_RAJ", "advised_by", "Append-only provenance & temporal claim graph", "work", "m28", "append-only evidence records"),
        rel("R67", "P_PRIYA", "P_INGRID", "advised_by", "Few-shot voice calibration & style metrics", "work", "m29", "Sampling 5-8 recent owner messages"),
        rel("R68", "P_NOAH", "P_RAJ", "academic_peers", "Co-authored workshop note on auditable memory", "work", "m28", "avoids silent profile drift"),

        # OSS Community cluster (including 2-hop connections!)
        rel("R69", "P_KAI", "P_NINA", "community_peers", "Co-reviewing cross-agent skill conventions", "community", "m37", "one-paste bootstrap prompt"),
        rel("R70", "P_KAI", "P_TOMAS", "community_peers", "Phase 0 markdown & vault adapter recipes", "community", "m38", "Obsidian vaults + Markdown meeting notes"),
        rel("R71", "P_CHLOE", "P_YUKI", "collaborates_with", "CJK font stack & bilingual layout QA", "community", "m39", "Reviewed CJK typography"),
        rel("R72", "P_KAI", "P_FATIMA", "community_peers", "Local corpus indexing speed benchmarks", "community", "m36", "Agent-as-Adapter Phase 0"),
        rel("R73", "P_NINA", "P_LEO", "community_peers", "Refining Tier 2 escalation alert prompts", "community", "m37", "Claude Code and Codex"),
        rel("R74", "P_SANA", "P_MEILING", "community_peers", "Warm editorial palette & zoom shortcuts", "community", "m16", "compact editorial palette"),
        rel("R75", "P_NOAH", "P_SAMIR", "community_peers", "Offline-only HTML graph privacy verification", "community", "m23", "physically separated from work packs"),
        rel("R76", "P_DANIEL", "P_MINA", "friend", "Comparing Markdown Persona Packs vs RAG", "community", "m40", "personal memory I can actually inspect"),
        rel("R77", "P_DAVID", "P_KEVIN", "friend", "Open-source noncommercial licensing strategy", "community", "m26", "PolyForm Noncommercial 1.0.0"),

        # --- Rich Evidence-Backed Facts Across All Circles ---
        # Owner facts (8 rich facts -> central anchor)
        fact("F01", "P_ALEX", "Engineering Principle", "Keeps core Mirrorborn scripts strictly Python 3.10+ stdlib with zero third-party dependencies", "work_career", "architecture", "2026-12-04", "m06", "Keep it zero-dep—no pandas, no pydantic, no heavy build chain."),
        fact("F02", "P_ALEX", "Launch Gate", "Requires polished EN/ZH synthetic graphs and zero-failure release_check.py before public v1 launch", "projects", "launch", "2026-12-11", "m18", "Only if both EN and ZH synthetic graphs look great and release_check passes with zero warnings."),
        fact("F03", "P_ALEX", "Privacy Architecture", "Compiles each authorized scope (work/public/full) into its own physically isolated Markdown directory", "projects", "security", "2026-12-13", "m24", "100%. Each scope compiles to its own standalone Markdown directory."),
        fact("F04", "P_ALEX", "Licensing Decision", "Selected PolyForm Noncommercial 1.0.0 so personal/research use is free while commercial use requires authorization", "work_career", "licensing", "2026-12-15", "m27", "switched LICENSE to PolyForm-Noncommercial-1.0.0."),
        fact("F05", "P_ALEX", "Onboarding Strategy", "Provides a one-paste self-adapting bootstrap prompt at the top of README for any personal agent", "projects", "architecture", "2026-12-12", "m20", "Plus a one-paste bootstrap prompt right at the top of README so any agent self-installs."),
        fact("F06", "P_ALEX", "UI Interaction Principle", "Prefers toggle-on-second-click node selection and crisp scannable inspector rows over dense walls of text", "projects", "graph-ui", "2026-12-05", "m08", "Clicking a selected node a second time should reset back to the owner overview."),
        fact("F07", "P_ALEX", "Release Hygiene Mandate", "Mandates fail-closed regex scanning in release_check.py for local paths, private emails, and API keys", "projects", "security", "2026-12-06", "m10", "Make sure release_check.py fails closed on any local user paths, emails, or API keys."),
        fact("F08", "P_ALEX", "Holiday Travel", "Booked Dec 30 evening flight home for New Year's family dinner", "lifestyle", "personal", "2026-12-19", "m42", "Booked the Dec 30 evening flight already, don't worry."),

        # Core Eng & Design facts
        fact("F09", "P_MAYA", "Relocation", "Moving design studio to Seattle in January 2027", "lifestyle", "team", "2026-12-03", "m03", "I'm moving my design studio to Seattle in January."),
        fact("F10", "P_MAYA", "Graph Visual System", "Designed the organic force-directed graph, muted editorial palette, and compact 46/54 split layout", "work_career", "graph-ui", "2026-12-01", "m01", "lock the force-directed graph physics and hover card layout"),
        fact("F11", "P_LIAM", "Zero-Dep Pipeline", "Maintains Python 3.10+ stdlib compilation pipeline passing 64 tests in 0.4s on Windows and macOS", "work_career", "architecture", "2026-12-04", "m05", "Zero-dep Python 3.10 stdlib build passed all 64 tests in 0.4s across Windows and macOS."),
        fact("F12", "P_CHLOE", "Bilingual Graph UI", "Implemented instant EN/ZH toggle, richness-scaled node sizing, and click-to-expand modal reading cards", "projects", "graph-ui", "2026-12-05", "m07", "Wired the EN/ZH bilingual toggle, richness-scaled node radii, and modal reading cards"),
        fact("F13", "P_MARCUS", "Tier 3 Hard Blocks", "Enforced unconditional hard blocks on password managers, checkout pages, elevated OS prompts, and destructive commands", "projects", "security", "2026-12-06", "m09", "Locked Tier 3 hard blocks: password managers, checkout flows, elevated prompts, and destructive shell commands."),
        fact("F14", "P_PRIYA", "Voice Calibration Eval", "Prepared voice-style calibration benchmark and holdout eval harness for v0.2", "projects", "evals", "2026-12-07", "m11", "Voice-style calibration benchmark and holdout eval harness are ready for v0.2."),
        fact("F15", "P_KENJI", "Compiler Scaling", "Verified deterministic scope compilation handles 250+ people graphs in under 120ms", "projects", "architecture", "2026-12-08", "m12", "Verified deterministic scope compilation handles 250+ people graphs in under 120ms."),
        fact("F16", "P_TARO", "Collision-Free Layout", "Tuned radial cluster repulsion and AABB label solver so dense 50-node graphs stay overlap-free", "projects", "graph-ui", "2026-12-09", "m13", "Tuned radial repulsion and AABB label collision solver so dense 50-node clusters stay readable."),
        fact("F17", "P_CLAIRE", "Spec Authoring", "Completed corpus-v1.md, persona-pack-v1.md, and action-policy-v1.md with minimal copy-paste examples", "projects", "docs", "2026-12-09", "m14", "Finished spec/corpus-v1.md and spec/persona-pack-v1.md with minimal copy-paste examples."),
        fact("F18", "P_DEVON", "Delta Regression Suite", "Built deterministic regression fixtures covering nightly delta merges and superseded-claim archiving", "projects", "architecture", "2026-12-10", "m15", "Added regression fixtures for nightly delta merging and superseded-claim archiving."),
        fact("F19", "P_SANA", "Delta Badge Design", "Crafted high-legibility emerald (+NEW) and amber (UPDATED) pill badges for delta-diff views", "projects", "graph-ui", "2026-12-10", "m16", "Built the compact editorial palette and pill-style +NEW / UPDATED delta badges"),
        fact("F20", "P_GABE", "One-Step Render UX", "Made --corpus optional in render_graph_view.py so any knowledge.json renders to HTML in one command", "projects", "architecture", "2026-12-04", "m05", "Zero-dep Python 3.10 stdlib build"),

        # Leadership & Product facts
        fact("F21", "P_SOFIA", "Launch Coordination", "Coordinating Dec 28 public v1 release gates and partner pilot readiness", "projects", "launch", "2026-12-11", "m17", "Are we targeting Dec 28 for the public v1 release?"),
        fact("F22", "P_DAVID", "Modular Skill Strategy", "Championed 3 orthogonal skills (profile, update, act) so external agents never couple to internal files", "work_career", "architecture", "2026-12-12", "m19", "Shipping as 3 orthogonal skills makes Mirrorborn trivially pluggable"),
        fact("F23", "P_HANNAH", "Commercial Licensing", "Routes commercial licensing inquiries to personalcontext26@gmail.com under PolyForm Noncommercial 1.0.0", "work_career", "licensing", "2026-12-12", "m21", "Commercial licensing inbox is routed to personalcontext26@gmail.com."),
        fact("F24", "P_VICTOR", "Launch Storytelling", "Drafted Launch HN post and README narrative around inspectable, evidence-backed digital twins", "projects", "launch", "2026-12-13", "m22", "Drafted the Launch HN and GitHub README positioning"),
        fact("F25", "P_RACHEL", "Runtime Partnerships", "Coordinates Persona Pack compatibility across Today AI, Muse, Distinct, and OpenClaw", "projects", "ecosystem", "2026-12-16", "m30", "Today AI can mount persona-pack/work/ directly"),

        # Ecosystem Partner facts
        fact("F26", "P_ARIA", "Today AI Mounting", "Today AI mounts persona-pack/work/ directly as a read-only Markdown folder with zero custom glue", "projects", "ecosystem", "2026-12-16", "m30", "Today AI can mount persona-pack/work/ directly as a read-only Markdown folder."),
        fact("F27", "P_LUCAS", "Muse Compatibility", "Confirmed Muse personal agent reads CORE.md and people/*.md cleanly on first mount", "projects", "ecosystem", "2026-12-18", "m33", "Muse agent successfully consumed CORE.md + people/*.md on first mount."),
        fact("F28", "P_AMARA", "Distinct Cron Sync", "Wired nightly mirrorborn-update directly into Distinct's native cron scheduler", "projects", "ecosystem", "2026-12-18", "m34", "Distinct personal agent wired nightly mirrorborn-update into its native cron scheduler."),
        fact("F29", "P_DIEGO", "OpenClaw Safety Hook", "Built OpenClaw gateway adapter reading action-policy.md to trigger Tier 2 confirmation pings", "projects", "security", "2026-12-18", "m35", "OpenClaw gateway adapter reads action-policy.md directly to enforce Tier 2 confirmation pings."),
        fact("F30", "P_MATEO", "IM Draft Validation", "Verified mirrorborn-act Tier 0 draft mode across Slack and Telegram with zero bot boilerplate", "projects", "ecosystem", "2026-12-17", "m31", "Tested mirrorborn-act in Tier 0 draft mode across Slack and Telegram"),
        fact("F31", "P_ZARA", "Enterprise Interest", "Requested commercial license pricing for deploying scoped Persona Packs across her engineering org", "projects", "licensing", "2026-12-17", "m32", "Our platform team wants a commercial license quote once v1 is public."),
        fact("F32", "P_SORA", "Calendar Free-Slots", "Prototyped read-only calendar free-slot verification for Tier 1 habitual scheduling replies", "projects", "ecosystem", "2026-12-18", "m34", "native cron scheduler"),
        fact("F33", "P_EMIL", "Notion Phase 0 Pilot", "Tested Agent-as-Adapter Phase 0 over exported Notion project pages and weekly standup notes", "projects", "ecosystem", "2026-12-16", "m30", "read-only Markdown folder"),

        # Advisory facts
        fact("F34", "P_NOAH", "Isolation Mandate", "Advised physical per-scope directory separation rather than prompt-only confidentiality rules", "projects", "security", "2026-12-13", "m23", "Keep personal scopes physically separated from work packs—never rely on prompt instructions alone."),
        fact("F35", "P_EVELYN", "Graduated Autonomy", "Validated that 4-tier graduated autonomy dramatically increases user comfort with action-taking twins", "projects", "security", "2026-12-14", "m25", "Graduated 4-tier autonomy builds real user trust."),
        fact("F36", "P_OWEN", "License Selection", "Recommended PolyForm Noncommercial 1.0.0 to keep personal/academic use open while reserving commercial rights", "work_career", "licensing", "2026-12-15", "m26", "Use PolyForm Noncommercial 1.0.0 instead of MIT"),
        fact("F37", "P_RAJ", "Temporal Provenance", "Advised modeling claims as append-only evidence records with explicit time validity to prevent silent drift", "projects", "architecture", "2026-12-15", "m28", "Treating claims as append-only evidence records with time validity avoids silent profile drift."),
        fact("F38", "P_INGRID", "Voice Grounding", "Recommended sampling 5–8 recent self-typed messages in the active chat over static persona adjectives", "projects", "evals", "2026-12-16", "m29", "Sampling 5-8 recent owner messages before drafting beats static adjectives"),

        # OSS Community & Friends facts
        fact("F39", "P_KAI", "Phase 0 Endorsement", "Endorsed Agent-as-Adapter Phase 0 for ingesting arbitrary chat exports without IM vendor lock-in", "projects", "architecture", "2026-12-18", "m36", "Love the Agent-as-Adapter Phase 0 idea—no brittle platform-specific exporters."),
        fact("F40", "P_NINA", "Bootstrap Verification", "Confirmed the one-paste bootstrap prompt installs all 3 skills cleanly in Claude Code and Codex", "projects", "launch", "2026-12-19", "m37", "Tested the one-paste bootstrap prompt in Claude Code and Codex—worked on first try."),
        fact("F41", "P_TOMAS", "Obsidian Recipe", "Contributed a Phase 0 ingestion recipe for Obsidian vaults and Markdown meeting notes", "projects", "ecosystem", "2026-12-19", "m38", "Contributed a Phase 0 ingestion recipe for Obsidian vaults + Markdown meeting notes."),
        fact("F42", "P_YUKI", "CJK Typography Audit", "Audited Chinese/Japanese typography and zero-wrap label spacing across Safari, Chrome, and Edge", "projects", "graph-ui", "2026-12-19", "m39", "Reviewed CJK typography and bilingual label wrapping"),
        fact("F43", "P_DANIEL", "Inspectable Memory", "Praised Mirrorborn's interactive graph for making personal agent memory auditable instead of opaque", "projects", "graph-ui", "2026-12-19", "m40", "finally a personal memory I can actually inspect and audit."),
        fact("F44", "P_RYAN", "Ski Plan", "Organizing mid-January Tahoe ski trip", "lifestyle", "personal", "2026-12-20", "m43", "Ski trip in Tahoe still on for mid-January?"),

        # --- Nightly Delta D20261221 (+6 NEW people, +6 UPDATED people, 18 new claims/edges!) ---
        rel("D01", "P_ALEX", "P_ELENA", "colleague", "DevRel lead for interactive walkthrough", "work", "m44", "produce the 60-second interactive graph & Persona Pack walkthrough", added_in="D20261221"),
        rel("D02", "P_ELENA", "P_MAYA", "collaborates_with", "Coordinating visual polish for README showcase", "work", "m46", "high-DPI README screenshots", added_in="D20261221"),
        rel("D03", "P_ALEX", "P_ETHAN", "collaborator", "Local LLM hardware benchmark partner", "work", "m48", "Benchmarking Mirrorborn Persona Pack with local Ollama models", added_in="D20261221"),
        rel("D04", "P_ETHAN", "P_KENJI", "collaborates_with", "Profiling local context window & pack size", "work", "m48", "RTX 5090 workstation", added_in="D20261221"),
        rel("D05", "P_ALEX", "P_BEN", "friend", "Former engineering teammate", "community", "m49", "Saw the dense 50-node multi-circle graph preview", added_in="D20261221"),
        rel("D06", "P_ALEX", "P_NADIA", "collaborator", "macOS v1.1 voice+screen desktop agent partner", "work", "m51", "macOS voice+screen desktop agent prototype for Mirrorborn v1.1", added_in="D20261221"),
        rel("D07", "P_NADIA", "P_EVELYN", "advised_by", "Human-priority interruption & overlay HCI", "work", "m51", "macOS voice+screen desktop agent prototype", added_in="D20261221"),
        rel("D08", "P_KAI", "P_OSCAR", "community_peers", "GitHub Pages static graph publishing workflow", "community", "m52", "GitHub Actions workflow template for publishing interactive graphs", added_in="D20261221"),
        rel("D09", "P_NOAH", "P_HELENA", "academic_peers", "Co-reviewing physical scope isolation as a privacy standard", "work", "m53", "physical scope isolation as a practical privacy pattern", added_in="D20261221"),
        fact("D10", "P_ELENA", "Walkthrough Script", "Filming 60-second showcase highlighting multi-circle force graph and nightly delta diff view", "projects", "launch", "2026-12-21", "m45", "Let's highlight the multi-circle force graph and nightly delta diff view first.", added_in="D20261221"),
        fact("D11", "P_MAYA", "Delta Pill Polish", "Shipped emerald (+NEW) and amber (UPDATED) delta pill badges plus high-DPI README screenshots", "projects", "graph-ui", "2026-12-21", "m46", "Polished emerald (+NEW) and amber (UPDATED) delta pill badges and high-DPI README screenshots.", added_in="D20261221"),
        fact("D12", "P_ETHAN", "Local Model Benchmark", "Verified low-latency Persona Pack inference with local Ollama models on RTX 5090", "projects", "ecosystem", "2026-12-21", "m48", "Benchmarking Mirrorborn Persona Pack with local Ollama models on an RTX 5090 workstation.", added_in="D20261221"),
        fact("D13", "P_BEN", "Graph Preview Feedback", "Highlighted the 50-node multi-circle graph as a major leap over opaque vector memory", "interests", "graph-ui", "2026-12-21", "m49", "Saw the dense 50-node multi-circle graph preview—huge leap over opaque vector stores.", added_in="D20261221"),
        fact("D14", "P_LIAM", "Windows UTF-8 Tests", "Added automated Windows UTF-8 test coverage for compile_persona_pack.py and render_delta_graph_view.py", "projects", "architecture", "2026-12-21", "m50", "Added Windows UTF-8 test coverage for compile_persona_pack.py and render_delta_graph_view.py.", added_in="D20261221"),
        fact("D15", "P_NADIA", "v1.1 Desktop Prototype", "Prototyping a macOS voice+screen desktop agent wired to Mirrorborn's 4-tier action-policy.md", "projects", "ecosystem", "2026-12-21", "m51", "Planning a macOS voice+screen desktop agent prototype for Mirrorborn v1.1.", added_in="D20261221"),
        fact("D16", "P_OSCAR", "GitHub Pages Action", "Submitted a zero-config GitHub Actions template to publish interactive HTML graphs on GitHub Pages", "projects", "launch", "2026-12-21", "m52", "Submitted a GitHub Actions workflow template for publishing interactive graphs on GitHub Pages.", added_in="D20261221"),
        fact("D17", "P_HELENA", "Privacy Pattern Note", "Published a policy review endorsing Mirrorborn's physical per-scope directory isolation", "projects", "security", "2026-12-21", "m53", "Published a review note praising Mirrorborn's physical scope isolation as a practical privacy pattern.", added_in="D20261221"),
        fact("D18", "P_SOFIA", "v1.0 Readiness Sign-off", "Confirmed EN/ZH graphs, 3 skills, and zero-failure release_check meet v1.0 launch criteria", "projects", "launch", "2026-12-21", "m45", "highlight the multi-circle force graph and nightly delta diff view first", added_in="D20261221"),
    ]

    knowledge_full = {
        "owner": "P_ALEX",
        "people": people_list,
        "claims": claims,
        "dyads": [
            {"person": "P_MAYA", "closeness": "close", "registers": ["direct", "creative"], "summary": "Fast, crisp design reviews with clear visual constraints and warm rapport.", "warmth": {"level": 4, "label": "warm", "reason": "Direct encouragement and zero fluff.", "evidence": [{"message_id": "m04", "quote": "Huge upgrade. Let's grab coffee before you fly out."}]}, "evidence": [{"message_id": "m02", "quote": "Yep, keep node labels crisp and right-pane rows scannable."}]},
            {"person": "P_LIAM", "closeness": "close", "registers": ["concise", "technical"], "summary": "High-trust engineering syncs focused on zero-dependency simplicity.", "warmth": {"level": 4, "label": "warm", "reason": "Short, high-signal mutual respect.", "evidence": [{"message_id": "m06", "quote": "Clean. Keep it zero-dep—no pandas, no pydantic."}]}, "evidence": [{"message_id": "m06", "quote": "Clean. Keep it zero-dep—no pandas, no pydantic."}]},
            {"person": "P_DAVID", "closeness": "close", "registers": ["strategic", "direct"], "summary": "Co-founder alignment on modular 3-skill architecture and ecosystem openness.", "warmth": {"level": 4, "label": "warm", "reason": "Shared product instincts and rapid agreement.", "evidence": [{"message_id": "m20", "quote": "Agreed. Plus a one-paste bootstrap prompt right at the top of README"}]}, "evidence": [{"message_id": "m20", "quote": "Agreed. Plus a one-paste bootstrap prompt right at the top of README"}]},
            {"person": "P_SOFIA", "closeness": "close", "registers": ["structured", "milestone-driven"], "summary": "Launch-gate discussions balancing visual quality with deterministic release checks.", "warmth": {"level": 3, "label": "steady", "reason": "Crisp decision-making on launch dates.", "evidence": [{"message_id": "m18", "quote": "Only if both EN and ZH synthetic graphs look great and release_check passes"}]}, "evidence": [{"message_id": "m18", "quote": "Only if both EN and ZH synthetic graphs look great and release_check passes"}]},
            {"person": "P_NOAH", "closeness": "close", "registers": ["rigorous", "privacy-first"], "summary": "Security reviews emphasizing structural physical isolation over prompt-only policies.", "warmth": {"level": 3, "label": "steady", "reason": "Principled architectural alignment.", "evidence": [{"message_id": "m24", "quote": "100%. Each scope compiles to its own standalone Markdown directory."}]}, "evidence": [{"message_id": "m24", "quote": "100%. Each scope compiles to its own standalone Markdown directory."}]},
            {"person": "P_ARIA", "closeness": "close", "registers": ["collaborative", "ecosystem"], "summary": "Smooth partner integration validating zero-code Markdown Persona Pack mounting.", "warmth": {"level": 4, "label": "warm", "reason": "Enthusiastic partner feedback.", "evidence": [{"message_id": "m30", "quote": "Today AI can mount persona-pack/work/ directly as a read-only Markdown folder."}]}, "evidence": [{"message_id": "m30", "quote": "Today AI can mount persona-pack/work/ directly as a read-only Markdown folder."}]},
            {"person": "P_SAM", "closeness": "inner", "registers": ["casual", "family"], "summary": "Relaxed sibling banter about family holidays (excluded from work scope).", "warmth": {"level": 5, "label": "very warm", "reason": "Close family tie.", "evidence": [{"message_id": "m42", "quote": "Booked the Dec 30 evening flight already, don't worry."}]}, "evidence": [{"message_id": "m42", "quote": "Booked the Dec 30 evening flight already, don't worry."}]},
        ],
        "rules": [
            {"id": "RL01", "title": "Keep replies to 1–2 direct spoken lines", "principle": "Answer directly with zero assistant fluff; affirm or set a clear constraint in 1–2 short lines.", "profile_layer": "common", "applies_to": "all", "subclaims": [{"text": "Avoid numbered essays or robotic greetings in everyday chat."}]},
            {"id": "RL02", "title": "Enforce physical scope isolation over prompt rules", "principle": "Never rely on prompt wording alone to hide private contacts; compile separate physical directories per scope.", "profile_layer": "common", "applies_to": "work", "subclaims": [{"text": "Private family and personal friends must never appear inside persona-pack/work/."}]},
            {"id": "RL03", "title": "Hold all commitments & deadlines at Tier 2", "principle": "Any external promise, launch date commitment, or commercial quote must pause for explicit owner approval.", "profile_layer": "common", "applies_to": "work", "subclaims": [{"text": "Route commercial licensing inquiries to personalcontext26@gmail.com."}]},
            {"id": "RL04", "title": "Prefer zero-dependency stdlib simplicity", "principle": "Reject heavy runtime dependencies in core scripts so any personal agent can run Mirrorborn anywhere.", "profile_layer": "common", "applies_to": "work", "subclaims": [{"text": "Python 3.10+ standard library only for all core build and render scripts."}]},
            {"id": "RL05", "title": "Separate diagnostic inference from owner precedent", "principle": "Clearly labeled diagnostic troubleshooting from in-scope evidence is allowed at Tier 1; any opinion, recommendation, tradeoff, or personal decision with no clear precedent in the Persona Pack drops to Tier 2 Hold & Escalate.", "profile_layer": "common", "applies_to": "all", "subclaims": [{"text": "Sample 5–8 recent self-typed messages in the active chat before drafting."}]},
        ],
        "queue": [],
    }
    write_json(HERE / "knowledge-full.json", knowledge_full)
    write_json(HERE / "scope-work.json", {
        "note": "Work scope: physically exclude private family & personal friends (Sam, Mom, Ryan, Jess) and personal holiday/ski claims.",
        "drop_people": ["P_SAM", "P_MEI", "P_RYAN", "P_JESS"],
        "drop_claims": ["F08", "F44"],
    })
    write_json(HERE / "delta-report.json", {
        "version": "D20261221",
        "new_people": [
            {"id": "P_ELENA", "name": "Elena Park"},
            {"id": "P_ETHAN", "name": "Ethan Cole"},
            {"id": "P_BEN", "name": "Ben Foster"},
            {"id": "P_NADIA", "name": "Nadia Benali"},
            {"id": "P_OSCAR", "name": "Oscar Lind"},
            {"id": "P_HELENA", "name": "Dr. Helena Vance"},
        ],
        "new_claims": [f"D{i:02d}" for i in range(1, 19)],
    })

    subprocess.run([
        sys.executable, str(PROFILE_SCRIPTS / "apply_scope.py"),
        "--knowledge", str(HERE / "knowledge-full.json"),
        "--scope", str(HERE / "scope-work.json"),
        "--out", str(HERE / "knowledge-work.json"),
    ], check=True)
    subprocess.run([
        sys.executable, str(PROFILE_SCRIPTS / "render_graph_view.py"),
        "--knowledge", str(HERE / "knowledge-work.json"),
        "--corpus", str(corpus_dir),
        "--out", str(HERE / "view-work.html"),
    ], check=True)
    subprocess.run([
        sys.executable, str(UPDATE_SCRIPTS / "render_delta_graph_view.py"),
        "--knowledge", str(HERE / "knowledge-work.json"),
        "--corpus", str(corpus_dir),
        "--delta-report", str(HERE / "delta-report.json"),
        "--out", str(HERE / "delta-view-work.html"),
    ], check=True)
    subprocess.run([
        sys.executable, str(PROFILE_SCRIPTS / "compile_persona_pack.py"),
        "--knowledge", str(HERE / "knowledge-work.json"),
        "--scope", "work",
        "--out", str(HERE / "persona-pack" / "work"),
    ], check=True)
    print("Rich multi-circle synthetic example (Alex Chen, 50+ nodes) generated and verified successfully.")


if __name__ == "__main__":
    main()
