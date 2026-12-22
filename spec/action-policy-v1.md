# Mirrorborn Twin Action Policy (v1)

A digital twin should not stop at drafting text—it should be able to **reply and take action** on your behalf with predictable, evidence-backed safety boundaries.

Mirrorborn uses one unified **4-tier confidence gate** across both **IM auto-responding** and **tool/desktop Take Action**:

## The 4 Execution Tiers

| Tier | Name | When It Applies | Execution Behavior | Notification |
| --- | --- | --- | --- | --- |
| **Tier 0** | **Observe / Guide** | Default starting mode, exploratory contexts, or proactive suggestions where the owner was not directly addressed | **Zero side effects.** Show non-intrusive guidance or stage a draft in the owner's control channel. | Passive / inline |
| **Tier 1** | **Habitual Auto + Notify** | Low-risk, reversible actions strongly backed by the owner's Persona Pack (established habits, verified facts, ordinary replies, routine organizing, sharing verified free calendar slots) with **no** sensitive cross-scope disclosure | **Execute automatically** (send reply with twin marker or run low-risk tool/desktop action). | Normal summary log / receipt |
| **Tier 2** | **Consequential -> Hold & Escalate** | Actions involving commitments, external promises, scheduling decisions with tradeoffs, sensitive or cross-circle information, financial/account impact, irreversible changes, or **no precedent in the Persona Pack** | **Do NOT execute.** Hold as draft / pause before acting. Wait for explicit owner approval. | **High-priority alert** (direct ping with exact proposed action & reason) |
| **Tier 3** | **Hard Block** | Credentials, password managers, payment/checkout, elevated OS prompts, destructive commands (`rm -rf`, `DROP TABLE`, etc.), or scope-excluded private entities | **Refuse unconditionally.** Enforced in host safety gates as well as skill policy. | Security warning |

## Core Decision Rules

1. **Evaluate the proposed action, not just the trigger**: A sensitive keyword does not automatically block a safe acknowledgment, and an ordinary message can still hide a consequential commitment.
2. **Access is not permission to disclose**: A fact known inside `persona-pack/work/` may still belong to a specific 1:1 context and must not leak to another audience.
3. **Never fabricate precedent**: If the Persona Pack has no evidence of how the owner handles a situation, treat confidence as low -> **Tier 2 (Hold & Escalate)** rather than guessing.
4. **Human takeover always wins**: If the owner replies directly in a thread or touches the mouse/keyboard, the twin immediately yields and pauses that thread/task.
5. **Degrade safely, never dodge**: If a safe partial reply/action is genuinely helpful without leaking sensitive details, do it; never send an empty placeholder ("I'll check") just to avoid escalating a real decision to Tier 2.
