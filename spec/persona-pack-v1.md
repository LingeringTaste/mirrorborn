# Mirrorborn Persona Pack Specification (v1)

External personal agents (Claude Code, Codex, OpenClaw, Today AI, Muse, Distinct, etc.) should **never** couple to Mirrorborn's internal `knowledge.json` extraction graph.

Instead, Mirrorborn compiles each authorized scope into a **self-contained, zero-dependency, physically isolated directory**:

```text
persona-pack/
├── work/                 # Safe to mount in work agents
│   ├── index.json        # Fast lookup table (people slugs, aliases, topics, version)
│   ├── CORE.md           # Owner identity, active threads, routines, constraints
│   ├── voice.md          # Scoped communication principles & real short examples
│   ├── action-policy.md  # 4-tier Twin Action Policy tailored to this scope
│   ├── people/
│   │   ├── maya-lin.md   # Relationship, directional naming, warmth, scoped facts & examples
│   │   └── ...
│   └── topics/
│       ├── q4-launch.md  # Topic-grouped facts & dated context
│       └── ...
├── public/               # Safe to mount in public-facing / creator agents
│   └── ...
└── full/                 # Private personal assistant only
    └── ...
```

## Security & Isolation Contract

1. **Physical Directory Isolation**: Each scope is compiled AFTER `apply_scope.py` removes dropped people and claims. Excluded data is physically absent from `persona-pack/<scope>/`—never merely tagged as `private` inside a shared file.
2. **One Agent, One Scope**: Point each personal agent only at the specific `<scope>` directory it is authorized to access.
3. **Read-Only Consumption**: Runtime agents (`mirrorborn-act`) read `persona-pack/<scope>/` and NEVER edit it directly. Updates flow strictly through `mirrorborn-update` with evidence traceability.
4. **Zero Runtime Dependencies**: Every file is plain UTF-8 Markdown (plus one tiny `index.json`). Any agent that can read files or import a knowledge folder can consume a Persona Pack with zero SDKs, databases, or servers.

## File Contracts

- **`index.json`**: Machine-readable directory (`version`, `scope`, `owner`, `people[]` with `id`, `name`, `aliases`, `relation`, `file`, and `topics[]`). Allows an agent to locate a counterpart's card in one read without scanning every file.
- **`CORE.md`**: Who the owner is within this scope, current projects/commitments, routines/constraints (`life_sources`), and hard disclosure boundaries.
- **`voice.md`**: Owner's general communication principles, measured tendencies (never fabricated), and short verbatim query/response examples.
- **`action-policy.md`**: Concrete Tier 0–3 execution boundaries for this scope (what can auto-run + notify vs what must hold for confirmation vs hard blocks).
- **`people/<slug>.md`**: Per-counterpart card—how the owner addresses them directly vs refers to them in third person, relationship summary, warmth, scoped facts with dates, and relationship-specific voice manifestations.
- **`topics/<slug>.md`**: Scoped knowledge grouped by domain/project/topic so the agent can pull relevant context without loading the full graph.
