# Separate Responder Judgment from Owner Authority and Tier the IM Host Contract

Mirrorborn separates **Diagnostic Inference** (factual/troubleshooting narrowing from in-scope observations, allowed at Tier 1 when labeled as uncertain) from **Opinion / Tradeoff Judgment** and **Owner Authority** (held at Tier 2 without precedent), keeps category/audience opt-in in **Host Enablement Config** outside the read-only **Persona Pack**, defines **Active Takeover** with a host-configured **Takeover Cooldown**, and splits the IM host contract into a mandatory baseline for all auto-sending hosts (with single-message Tier 1 sends for GUI hosts) plus additional requirements for API / multi-part hosts.

## Considered Options

- **Keep strict "no matching incident -> Tier 2" everywhere**: Rejected because it stalls routine, low-risk troubleshooting follow-ups (e.g., suggesting to inspect a raw file before blaming a viewer) even when no commitment or personal preference is at stake.
- **Allow broad "qualified professional inference" at Tier 1**: Rejected because ungrounded architectural recommendations or design tradeoffs spoken as `[Owner's twin]` dilute "Think Like You" fidelity and risk misrepresenting the owner's actual stance.
- **Store enablement switches inside `action-policy.md`**: Rejected to keep compiled Persona Packs pure, portable, read-only cognitive assets decoupled from per-host deployment permissions.
- **Treat all 4 IM host contract checks (including trigger revision IDs and multi-part reconciliation) as a flat gate for every host**: Rejected because GUI-driven desktop channels (e.g., Freefall over Teams/WeChat) lack message revision APIs and would be forced into permanent Tier 0 draft-only mode despite being able to enforce single-message Tier 1 safety.

## Consequences

- Hosts must maintain delivery state, **Host Enablement Config**, and **Takeover Cooldown** outside the Persona Pack, defaulting unconfigured categories and audiences to Tier 0.
- GUI hosts without atomic multi-part reconciliation must send Tier 1 replies as a single message (matching the existing 1–2 short line voice rule).
- Existing Persona Packs must be recompiled (`compile_persona_pack.py`) to receive the updated `action-policy.md` text.
