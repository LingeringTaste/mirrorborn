# Mirrorborn Corpus Contract (v1)

Mirrorborn separates **source ingestion** (flexible, agent-driven) from **graph compilation and incremental merging** (strict, deterministic, traceable).

Any data source—chat exports, email threads, meeting transcripts, agent sessions, notes, or daily work digests—enters the pipeline as a **3-file canonical corpus directory**:

```text
<corpus-dir>/
├── messages.jsonl
├── directory.json
└── manifest.json
```

## 1. `messages.jsonl`

One UTF-8 JSON object per line, ordered chronologically within each conversation.

| Field | Required | Type | Description |
| --- | --- | --- | --- |
| `id` | yes | string | Globally stable message ID. Never changes if re-exported; conflicting bodies under one ID fail merge. |
| `conversation_id` | yes | string | Stable thread/chat/document ID. |
| `author_id` | yes | string \| null | Account ID from `directory.json` (`null` if unknown). |
| `time` | yes | string \| null | ISO-8601 timestamp (`YYYY-MM-DDTHH:MM:SS±HH:MM` or `Z`), or `null` if unknown. |
| `type` | yes | string | `"text"`, `"system"`, `"image"`, `"file"`, `"audio"`, `"link"`, etc. |
| `text` | yes | string | Authored content (or typed placeholder for non-text media). Mask obvious secrets/tokens before writing. |
| `reply` | no | object | Optional `{ "ids": [...], "sender": "...", "summary": "..." }`. Quotes are context, not target-authored text. |
| `mentions` | no | array | Optional `[{ "term": "@name", "account": "acct_id" }]`. |

## 2. `directory.json`

Metadata for the owner, conversations, and known accounts:

```json
{
  "owner": "owner_account_id",
  "conversations": {
    "conv_1": {
      "id": "conv_1",
      "title": "Design Review",
      "kind": "group",
      "messages": 42,
      "owner_messages": 15,
      "first": "2026-10-01T09:00:00Z",
      "last": "2026-10-12T18:30:00Z",
      "members": ["owner_account_id", "acct_maya", "acct_liam"]
    }
  },
  "accounts": {
    "owner_account_id": { "nick": "Alex Chen", "remark": "", "alias": "alex" },
    "acct_maya": { "nick": "Maya Lin", "remark": "Maya (Design)", "alias": "maya" }
  }
}
```

- `kind` is `"direct"` (2-party) or `"group"` (multi-party or broadcast/notes).
- If a source has no display names or remarks (e.g., raw transcripts or notes), leave account metadata minimal—people and aliases are still discovered during scanning.

## 3. `manifest.json`

Provenance and coverage record:

```json
{
  "adapter": "custom-slack-export",
  "created_at": "2026-12-21T10:00:00Z",
  "window": { "start": "2026-09-01T00:00:00Z", "end": "2026-12-21T00:00:00Z" },
  "counts": { "conversations": 12, "messages": 1480, "owner_messages": 510 },
  "notes": "Excluded #random and automated bot notifications."
}
```

## 4. Delta Corpora (Incremental Runs)

An incremental run supplies only new messages in the exact same 3-file layout:
- `directory.json["owner"]` MUST match the base corpus owner ID.
- Existing conversations MUST reuse their base `conversation_id`.
- Every new message MUST have a new stable `id`. Including a few earlier messages as context is allowed if they are byte-identical to the base copy; `merge_corpus.py` rejects any ID whose body changed.
- Exclude the twin's own auto-generated replies so the persona never trains on its own synthetic outputs.

## 5. Agent-as-Adapter Principle

Mirrorborn does **not** lock you into one platform's export format. In Phase 0, your agent inspects whatever files or tools you provide, filters automated noise, asks you only when an essential boundary is ambiguous (e.g., which account is yours or which folders to exclude), and generates a small converter in your run directory that emits this 3-file corpus.
