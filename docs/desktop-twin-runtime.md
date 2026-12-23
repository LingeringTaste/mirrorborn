# Desktop Twin Runtime Guide: Freefall + Personal Agent + Mirrorborn

This guide explains how the **Live Desktop Twin Demo** is wired together:

- **Outbound Interaction Channel (Freefall)** — drives real desktop apps (Teams, Slack, WeChat, etc.) via screen + UI actions (reading messages, typing replies, clicking 👍 reactions) without requiring enterprise IM APIs.
- **Backend Reasoning Brain (Personal Agent)** — any personal agent (**Claude Code, Codex, OpenClaw, Today AI, Muse, Distinct**, or a custom agent loop) mounting ONE physically isolated `persona-pack/<scope>/` and the [`mirrorborn-act`](../skills/mirrorborn-act/SKILL.md) skill.
- **Human-in-the-Loop Control Plane (Telegram / Mobile)** — receives Tier 1 receipts with cited `CORE.md` / graph provenance, holds Tier 2 commitments for live approval or rewrite feedback, and sends immediate Tier 3 security/privacy alerts.

```mermaid
flowchart LR
  C["Counterpart<br/>(Human or another Agent / Mirrorborn)"] <-->|"Desktop UI (Teams / Slack / WeChat)"| F["Freefall<br/>Outbound Interaction Channel"]
  F <-->|"Message Event & Approved Action"| A["Personal Agent Backend<br/>(Claude Code / Codex / OpenClaw / etc.)"]
  P["persona-pack/&lt;scope&gt;/<br/>CORE.md · voice.md · action-policy.md"] -->|"Read-only Mount"| A
  A -->|"Tier 1: Auto-reply + Basis Receipt<br/>Tier 2: Hold & @You for Feedback<br/>Tier 3: Hard Block + Alert"| T["Mobile Control Plane<br/>(Telegram)"]
  T -->|"Send / Reject / Steer Feedback"| A
```

---

## Why Separate the Interaction Channel from the Brain?

1. **Channel-agnostic**: Freefall handles the messy desktop GUI (works across any app on macOS, even when no bot API exists). You can swap Freefall for a native IM bot adapter without touching your Persona Pack or policy.
2. **Agent-agnostic**: Your personal agent owns reasoning, tool use, and memory—Mirrorborn simply provides the isolated `persona-pack/<scope>/` files and the 4-tier gate (`action-policy.md`).
3. **Human-or-Agent Counterpart**: Because Freefall interacts through the same UI a human uses, the person on the other side of the chat can be a real teammate **or** another autonomous agent / Mirrorborn twin.

---

## 4-Tier Execution Contract

| Tier | Trigger Examples | Outbound Channel Action (Freefall) | Mobile Control Plane (Telegram) |
| --- | --- | --- | --- |
| **Tier 0** | Unfamiliar / default safe mode | No outbound action | Sends draft suggestion only |
| **Tier 1** | Routine Q&A backed by `CORE.md`, or social closing ("Thanks!") | Auto-replies in your voice (or clicks 👍 reaction) | Sends receipt + exact `Basis:` node |
| **Tier 2** | Pricing, timelines, external commitments, ambiguous requests | **Holds** (does not send) | Pings `#ActionRequired @you` with draft; waits for **Send / Don't Send / Custom Feedback** |
| **Tier 3** | API keys, credentials, private/excluded scope | **Hard-refuses** politely | Sends `#Blocked @you` security alert |

---

## Quick Wiring Checklist

1. **Build an isolated Persona Pack**
   - Run [`mirrorborn-profile`](../skills/mirrorborn-profile/SKILL.md) on your chosen local exports to generate `persona-pack/work/`.
   - Review `CORE.md`, `voice.md`, and `action-policy.md` to confirm your Tier 1 / Tier 2 / Tier 3 boundaries.
2. **Connect your Personal Agent backend**
   - Mount **only** `persona-pack/work/` (never `full/` or raw `knowledge.json`) into your agent (Claude Code, Codex, OpenClaw, etc.) with `mirrorborn-act`.
   - Start in **Tier 0 (Draft)** until you trust the tone and citations, then enable specific categories and audiences in your **host enablement config** (kept outside the read-only Persona Pack; unconfigured categories default to Tier 0).
3. **Attach Freefall as the outbound desktop channel**
   - Point Freefall at the target desktop chat window (e.g., Teams, Slack, WeChat) to observe incoming messages and execute only the actions returned by your Personal Agent backend (send text, click reaction, or hold).
   - Enforce the **mandatory IM host baseline** (`spec/action-policy-v1.md#im-host-contract`): per-conversation lock, pre-send re-check of newer turns and active takeover cooldown, anti-duplicate tracking, and **single-message Tier 1 sends** when the GUI host cannot atomically reconcile multi-part deliveries.
4. **Enable the Mobile Control Loop**
   - Route Tier 1 receipts (`Basis:`), Tier 2 `#ActionRequired @you` holds (supporting inline text feedback to rewrite in your voice before sending), and Tier 3 `#Blocked` alerts to your private Telegram bot chat.
