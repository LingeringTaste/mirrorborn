---
name: mirrorborn-profile
description: Build an evidence-backed personal knowledge graph, interactive HTML relationship view, and portable scoped Persona Pack from arbitrary user-supplied data (chats, emails, transcripts, notes, or agent sessions). Works with any language.
---

# Mirrorborn Profile Builder (`mirrorborn-profile`)

Build a grounded, evidence-backed digital persona of one person—what they know, who they interact with, how their voice changes across relationships, and what routines/constraints they live by—then render an interactive offline HTML graph (`view.html`) and compile physically isolated `persona-pack/<scope>/` directories that any personal agent can consume with zero dependencies.

All bundled scripts use **Python 3.10+ standard library only**. Never store private user data inside this skill folder; keep every run in a dedicated external run directory (e.g., `./runs/<name>/`).

## Core Principles

- **Source-agnostic (Agent-as-Adapter)**: Never assume a specific platform. Inspect whatever data the user provides (chat exports, emails, meeting transcripts, notes, coding-agent logs, etc.), filter automated noise, and emit the canonical 3-file corpus (`spec/corpus-v1.md`). Ask the user only when an essential boundary is ambiguous (e.g., which account belongs to the owner, or which folders/channels to exclude).
- **Read, don't sample**: Read every conversation the owner participates in end to end; record coverage honestly.
- **Evidence-backed & traceable**: Every claim carries verbatim quotes and timestamps. Jokes, hypotheticals, and forwarded noise are not facts.
- **Relationship-aware voice**: Extract communication principles + real short query/response examples, distinguishing shared traits from relationship-specific variations.
- **Physical scope isolation**: Compile each authorized scope (`work`, `public`, `full`, etc.) after `apply_scope.py` strips excluded people and claims, so runtime agents never see out-of-scope data.

## Pipeline

### Phase 0 — Dynamic Data Understanding & Corpus Normalization
1. Inspect the user's input directory/files or connected data tools.
2. Identify the owner account, human conversations vs automated bots/notifications, and any sensitive folders to exclude. If genuinely ambiguous, ask the user 1–2 concise clarifying questions.
3. Convert the source into the canonical 3-file corpus (`messages.jsonl`, `directory.json`, `manifest.json`) defined in `spec/corpus-v1.md`:
   - For arbitrary formats, write a small converter script inside the run directory (`<run>/convert.py`).
   - Reference adapters are bundled for inspiration: `scripts/adapters/agent_sessions.py` and `scripts/adapters/wechat_export.py`.
4. Seed roster and scan plan:
   ```bash
   python scripts/seed_roster.py --corpus <run>/corpus --out <run>/corpus/roster.json
   python scripts/plan_scan.py --corpus <run>/corpus --out <run>/plan.json
   ```

### Phase 1 — Parallel End-to-End Scanning
- Dispatch sub-agents (or sequential passes) using `scripts/chat_reader.py` to read every planned conversation end to end.
- Record people, scoped aliases, relations (including between third parties), dated facts, ongoing threads/routines (`life_sources`), and real behavior instances.
- Validate scan outputs with `scripts/verify_scan.py`.

### Phase 2 — Entity Resolution & Claim Consolidation
- Merge duplicate identities and resolve mentions globally with `scripts/apply_merge.py`.
- Partition and consolidate claims with `scripts/prepare_claim_inputs.py` and `scripts/verify_claims.py`.
- Compile canonical graph:
  ```bash
  python scripts/compile_graph.py \
    --resolved <run>/merge/resolved.json \
    --claims <run>/merge/claims \
    --decisions <run>/merge/decisions.json \
    --out <run>/merge/knowledge.json
  ```

### Phase 3 — Voice Principles, Naming & Behavior Calibration
- Consolidate behavior principles with linked real short examples (`scripts/prepare_rule_inputs.py`, `scripts/verify_rules.py`).
- Quantify directional naming & warmth (`scripts/naming_candidates.py`, `scripts/apply_naming.py`) and measured behavioral tendencies (`scripts/behavior_inputs.py`, `scripts/apply_behavior.py`) without inventing precision.

### Phase 4 — Scope, Interactive Graph View & Persona Pack Export
1. Apply scope filtering (e.g., `work`, `public`) using a `scope-<name>.json` (`{"note": "...", "drop_people": [...], "drop_claims": [...]}`):
   ```bash
   python scripts/apply_scope.py \
     --knowledge <run>/merge/knowledge.json \
     --scope <run>/scope-work.json \
     --out <run>/merge/knowledge-work.json
   ```
2. Render the interactive offline graph HTML:
   ```bash
   python scripts/render_graph_view.py \
     --knowledge <run>/merge/knowledge-work.json \
     --corpus <run>/corpus \
     --out <run>/view-work.html
   ```
3. Compile the portable, zero-dependency **Persona Pack** (`spec/persona-pack-v1.md`):
   ```bash
   python scripts/compile_persona_pack.py \
     --knowledge <run>/merge/knowledge-work.json \
     --scope work \
     --out <run>/persona-pack/work
   ```

## Deliverables
- `<run>/merge/knowledge.json` (canonical) & `<run>/merge/knowledge-<scope>.json` (scoped)
- `<run>/view-<scope>.html` (interactive relationship & evidence graph)
- `<run>/persona-pack/<scope>/` (ready to mount in `mirrorborn-act` or any personal agent)
- Concise run report: coverage counts, scopes applied, and any real ambiguities left for owner review.
