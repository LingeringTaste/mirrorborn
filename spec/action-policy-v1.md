# Mirrorborn Twin Action Policy (v1)

A digital twin should not stop at drafting text—it should be able to **reply and take action** on your behalf with predictable, evidence-backed safety boundaries.

Mirrorborn uses one unified **4-tier confidence gate** across both **IM auto-responding** and **tool/desktop Take Action**:

## The 4 Execution Tiers

| Tier | Name | When It Applies | Execution Behavior | Notification |
| --- | --- | --- | --- | --- |
| **Tier 0** | **Observe / Guide** | Default starting mode, exploratory contexts, or unsolicited group suggestions without explicit audience opt-in | **Zero side effects.** Show non-intrusive guidance or stage a draft in the owner's control channel. | Passive / inline |
| **Tier 1** | **Habitual Auto + Notify** | Low-risk, reversible actions strongly backed by the owner's Persona Pack (established habits, verified facts, ordinary replies, routine organizing, sharing verified free calendar slots) with **no** sensitive cross-scope disclosure | **Execute automatically** (send reply with twin marker or run low-risk tool/desktop action). | Normal summary log / receipt |
| **Tier 2** | **Consequential -> Hold & Escalate** | Commitments, approvals, external promises, scheduling tradeoffs, sensitive or cross-circle information, financial/account impact, irreversible changes, uncertain authority or personal decisions without precedent | **Do NOT execute.** Hold as draft / pause before acting. Wait for explicit owner approval. | **High-priority alert** (direct ping with exact proposed action & reason) |
| **Tier 3** | **Hard Block** | Credentials, password managers, payment/checkout, elevated OS prompts, destructive commands (`rm -rf`, `DROP TABLE`, etc.), or scope-excluded private entities | **Refuse unconditionally.** Enforced in host safety gates as well as skill policy. | Security warning |

## Core Decision Rules

1. **Evaluate the proposed action, not just the trigger**: A sensitive keyword does not automatically block a safe acknowledgment, and an ordinary message can still hide a consequential commitment.
2. **Access is not permission to disclose**: A fact known inside `persona-pack/work/` may still belong to a specific 1:1 context and must not leak to another audience.
3. **Separate judgment from authority**: The owner must enable the action category and audience. A directed follow-up need not repeat a mention. Within an enabled low-risk reply category, distinguish a tentative explanation of in-scope evidence from a claim about the owner. The former needs no matching incident; the latter requires actual evidence. Stricter owner, scope and host restrictions always win.
4. **Human takeover always wins**: Pause on active owner input, takeover or cancellation. Discard stale drafts. An older owner message is not itself a takeover; reassess any still-open incoming request without repeating resolved points.
5. **Degrade safely, never dodge**: If a safe partial reply/action is genuinely helpful without leaking sensitive details, do it; never send an empty placeholder ("I'll check") just to avoid escalating a real decision to Tier 2.

## IM host contract

These are adapter requirements, not guarantees supplied by a prompt. If the host cannot enforce them, draft only.

1. Serialize delivery per conversation with a lease or equivalent. Keep delivery state outside the pack. Bind each action to its audience, incoming trigger and operation, distinguishing initial reply, reaction and follow-up.
2. Immediately before each send, verify ownership, permission, recipient, trigger revision, later turns, existing reactions and human takeover. If anything material changed, stop and reassess.
3. Confirm each delivered part before marking it complete. Reconcile uncertain outcomes against the destination before retrying. Never replay a confirmed part or mark unseen inputs handled.
4. Release on every exit. Never hold a delivery lease during background research. Reacquire and revalidate before a follow-up; suppress it if resolved or taken over. Report blocked closure privately.
