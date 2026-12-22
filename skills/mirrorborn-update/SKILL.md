---
name: mirrorborn-update
description: Incrementally update a Mirrorborn personal profile from new daily/periodic data (dynamically understood from any source), render a delta-highlighted diff graph HTML, and refresh scoped Persona Packs.
---

# Mirrorborn Incremental Profile Updater (`mirrorborn-update`)

Keep a digital persona fresh without rebuilding from scratch. Run this on a schedule (e.g., nightly via your personal agent's native cron/heartbeat) or on demand whenever new conversations, emails, notes, or transcripts arrive.

## Phase 0 — Dynamic Delta Understanding
Just like `mirrorborn-profile`, the user decides what new material to feed in:
1. Inspect new content from whatever sources the user configured (local folders, chat exports, email/work MCP tools, agent session logs, or daily work digests).
2. Drop automated noise (bot alerts, system notifications, bulk broadcasts where the owner didn't participate) and **always exclude the twin's own auto-generated replies** so the profile never trains on synthetic outputs.
3. Ask the user only if an essential boundary or sensitivity classification is genuinely ambiguous.
4. Emit a 3-file **delta corpus** (`spec/corpus-v1.md` §4) into `<run>/deltas/<VERSION>/` (e.g., `D20261221`):
   - `directory.json["owner"]` MUST match the base corpus owner ID.
   - Continuing conversations MUST reuse their base `conversation_id`.
   - New messages MUST have stable new IDs (never mutate an existing ID's text).

## Phase 1 — Deterministic Incremental Pipeline
Using the scripts in `../mirrorborn-profile/scripts/`:

1. **Merge corpus**:
   ```bash
   python ../mirrorborn-profile/scripts/merge_corpus.py \
     --base <prior>/corpus --delta <delta-dir> --version <V> --out <new>/corpus
   ```
2. **Seed & plan delta scan** (reusing prior knowledge for identity continuity):
   ```bash
   python ../mirrorborn-profile/scripts/seed_roster.py --corpus <delta-dir> --prior <prior>/merge/knowledge.json --out <delta-dir>/roster.json
   python ../mirrorborn-profile/scripts/plan_scan.py --corpus <delta-dir> --prefix <V>_ --out <new>/plan.json
   ```
3. **Scan & merge delta**: scan `<delta-dir>` into `<new>/scans/`, then run `apply_merge.py`, `prepare_claim_inputs.py --existing <prior>/merge/knowledge.json`, and `verify_claims.py --corpus <new>/corpus --existing <prior>/merge/knowledge.json`.
4. **Apply delta & recompile graph**:
   ```bash
   python ../mirrorborn-profile/scripts/apply_delta.py \
     --base <prior> --delta-claims <new>/merge/delta-claims \
     --delta-resolved <new>/merge/delta-resolved.json --version <V> --out <new>
   python ../mirrorborn-profile/scripts/compile_graph.py \
     --resolved <new>/merge/resolved.json --claims <new>/merge/claims \
     --decisions <prior-decisions...> <new>/merge/delta-decisions.json \
     --out <new>/merge/knowledge.json
   ```

## Phase 2 — Scope, Delta Diff Graph & Persona Pack Refresh
1. Re-apply each active scope file (`apply_scope.py`), adding any newly discovered private/ask-first entities to `scope-<name>.json` first.
2. Render the **Delta Diff Graph HTML** (highlights new nodes in green, changed nodes in amber with hover diff cards, and per-person change banners):
   ```bash
   python scripts/render_delta_graph_view.py \
     --knowledge <new>/merge/knowledge-work.json \
     --corpus <new>/corpus \
     --delta-report <new>/merge/delta-report.json \
     --out <new>/delta-view-work.html
   ```
3. Recompile the Persona Pack so downstream agents immediately pick up fresh context:
   ```bash
   python ../mirrorborn-profile/scripts/compile_persona_pack.py \
     --knowledge <new>/merge/knowledge-work.json \
     --scope work \
     --out <new>/persona-pack/work
   ```
4. Post a concise digest to the owner: new people, updated nodes, new/superseded claims, link to `delta-view-<scope>.html`, and any items needing scope confirmation.
