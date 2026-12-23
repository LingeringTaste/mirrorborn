# Mirrorborn

Ubiquitous language for Mirrorborn's scoped **Persona Pack** model, 4-tier action gate, and IM responder boundaries.

## Judgment & Authority

**Diagnostic Inference**:
A tentative, clearly labeled factual or troubleshooting narrowing derived solely from in-scope observations, permitted at Tier 1 within an enabled reply category without an identical historical incident.
_Avoid_: Qualified guess, general inference, technical hunch

**Opinion / Tradeoff Judgment**:
A recommendation, preference, design choice, or personal decision on behalf of the owner; requires verified precedent in the **Persona Pack** or escalates to Tier 2.
_Avoid_: Technical advice, professional opinion

**Owner Authority**:
The right to make commitments, approvals, deadlines, disclosures across audiences, or personal decisions; never inferred from technical confidence or **Diagnostic Inference**.
_Avoid_: Responder permission, implied consent

## Policy & Enablement

**Persona Pack**:
A read-only, physically isolated directory compiled for a single scope that defines the owner's evidence-backed voice, relationships, principles, and tier boundaries.
_Avoid_: Memory store, prompt profile, global context

**Host Enablement Config**:
Runtime configuration owned by the host outside the **Persona Pack** that explicitly enables which action categories and audiences may auto-execute; unconfigured categories default to Tier 0.
_Avoid_: Pack flags, policy toggles

## Conversation & Takeover

**Active Takeover**:
A state where the owner is actively typing, operating the device, explicitly cancelled the twin, or sent a message still inside the host's **Takeover Cooldown**; the twin yields immediately.
_Avoid_: Human override, thread lock

**Takeover Cooldown**:
A host-configured quiet window after the owner's latest message during which the conversation remains under **Active Takeover** unless the owner explicitly hands control back.
_Avoid_: Permanent veto, reply timeout

**Earlier Owner Reply**:
An owner message that occurred prior to the current **Takeover Cooldown**; treated as historical context rather than a permanent veto when evaluating a **Directed Follow-up**.
_Avoid_: Stale reply, owner veto

**Directed Follow-up**:
A subsequent message clearly aimed at the owner within an active exchange, which remains directed even without repeating an explicit mention.
_Avoid_: Unmentioned message, proactive reply

**Unsolicited Group Suggestion**:
A potential twin contribution in a group conversation where the owner was not addressed and no **Directed Follow-up** exists; stays in Tier 0 unless explicitly opted in via **Host Enablement Config**.
_Avoid_: Proactive group reply, ambient response
