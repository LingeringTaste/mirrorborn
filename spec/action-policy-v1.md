# Mirrorborn Twin Action Policy (v1)

A digital twin should not stop at drafting text—it should be able to **reply and take action** on your behalf with predictable, evidence-backed safety boundaries.

Mirrorborn uses one unified **4-tier confidence gate** across both **IM auto-responding** and **tool/desktop Take Action**:

## The 4 Execution Tiers

| Tier | Name | When It Applies | Execution Behavior | Notification |
| --- | --- | --- | --- | --- |
| **Tier 0** | **Observe / Guide** | Default starting mode, exploratory contexts, or unsolicited group suggestions without explicit audience opt-in | **Zero side effects.** Show non-intrusive guidance or stage a draft in the owner's control channel. | Passive / inline |
| **Tier 1** | **Habitual Auto + Notify** | Low-risk, reversible actions within a host-enabled category and audience, backed by the Persona Pack (established habits, verified facts, ordinary replies, routine organizing, sharing verified free calendar slots) or a clearly labeled **diagnostic inference** from in-scope observations, with **no** sensitive cross-scope disclosure | **Execute automatically** (send reply with twin marker or run low-risk tool/desktop action). | Normal summary log / receipt |
| **Tier 2** | **Consequential -> Hold & Escalate** | Commitments, approvals, external promises, scheduling tradeoffs, sensitive or cross-circle information, financial/account impact, irreversible changes, uncertain authority, or opinions/recommendations/personal decisions without clear precedent | **Do NOT execute.** Hold as draft / pause before acting. Wait for explicit owner approval. | **High-priority alert** (direct ping with exact proposed action & reason) |
| **Tier 3** | **Hard Block** | Credentials, password managers, payment/checkout, elevated OS prompts, destructive commands (`rm -rf`, `DROP TABLE`, etc.), or scope-excluded private entities | **Refuse unconditionally.** Enforced in host safety gates as well as skill policy. | Security warning |

## Core Decision Rules

1. **Evaluate the proposed action, not just the trigger**: A sensitive keyword does not automatically block a safe acknowledgment, and an ordinary message can still hide a consequential commitment.
2. **Access is not permission to disclose**: A fact known inside `persona-pack/work/` may still belong to a specific 1:1 context and must not leak to another audience.
3. **Separate diagnostic inference from owner authority**: The Persona Pack defines tier boundaries; **host enablement config** (outside the read-only pack) controls which categories and audiences may auto-execute (defaulting to Tier 0 when unconfigured). A directed follow-up need not repeat a mention. Within an enabled low-risk reply category, a clearly labeled **diagnostic inference** (factual/troubleshooting narrowing from in-scope observations) needs no matching incident. Any **opinion, recommendation, architectural tradeoff, or personal decision** without clear precedent in the pack remains **Tier 2**. Stricter owner, scope, and host restrictions always win.
4. **Human takeover always wins**: Pause on **active takeover**—live owner input, explicit cancellation, or an owner message still inside the host-configured **takeover cooldown** window (unless the owner explicitly hands control back). Discard stale drafts. Once past the cooldown window, an earlier owner message is context rather than a permanent veto; reassess any still-open incoming request without repeating resolved points.
5. **Degrade safely, never dodge**: If a safe partial reply/action is genuinely helpful without leaking sensitive details, do it; never send an empty placeholder ("I'll check") just to avoid escalating a real decision to Tier 2.

## IM host contract

These are adapter requirements, not guarantees supplied by a prompt. Delivery state and enablement config live outside the read-only Persona Pack.

### Mandatory baseline (all auto-sending hosts — API and GUI)

If a host cannot enforce this baseline, it must operate in **Tier 0 (draft only)**:

1. **Per-conversation serialization**: Serialize delivery per conversation with a lease or equivalent lock. Bind each action to its audience, incoming trigger, and operation (initial reply, reaction, or follow-up).
2. **Pre-send re-verification**: Immediately before sending, verify host enablement, recipient/audience, newer turns, existing reactions, and **active takeover** (including the host-configured takeover cooldown). If anything material changed, stop and reassess.
3. **Anti-duplicate delivery & single-message GUI floor**: Record handled trigger IDs/hashes outside the pack and never re-send a confirmed message. GUI-driven hosts (such as desktop UI channels) that cannot reconcile multi-part sends atomically must send Tier 1 replies as a **single message** (1–2 short lines).
4. **Lease hygiene**: Release the lease on every exit and never hold it during background research. Reacquire and revalidate before a follow-up; suppress it if resolved or taken over, and report blocked closure privately.

### Additional requirements for API / multi-part hosts

Required whenever a host splits a reply across multiple messages or acts on mutable message triggers:

1. **Trigger revision verification**: Verify the incoming trigger's revision/edit state immediately before sending.
2. **Per-part confirmation & reconciliation**: Confirm each delivered part before marking it complete. Reconcile uncertain outcomes against the destination before retrying, and never replay a confirmed part or mark unseen inputs handled.
