# Mirrorborn

**Evidence-backed personal knowledge graphs & portable, physically isolated Persona Packs that let any personal agent speak, think, and act like you.**

[中文说明 (README.zh-CN.md)](README.zh-CN.md) · [Persona Pack Spec](spec/persona-pack-v1.md) · [4-Tier Action Policy](spec/action-policy-v1.md) · [Desktop Runtime Guide (Freefall + Agent)](docs/desktop-twin-runtime.md)

<p align="center">
  <img src="assets/graph-en-delta.png" alt="Mirrorborn Interactive Multi-Circle Relationship & Nightly Delta-Diff Graph (EN)" width="100%" />
</p>

---

## Live Desktop Twin Demo

https://github.com/user-attachments/assets/3c86b9ef-8cf5-48e6-92b9-022addd757f8

<details>
<summary>Keynote 4-frame highlight storyboard &amp; HD video downloads (EN / 中文)</summary>

<p align="center">
  <img src="assets/demo-storyboard-en.png" alt="Live Desktop Twin Demo — 4-Tier Control & Evidence-Backed Reasoning Storyboard" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/LingeringTaste/mirrorborn/releases/download/v1.0.0/mirrorborn-demo-EN-final.mp4">Download HD Video (67s · English)</a> ·
  <a href="https://github.com/LingeringTaste/mirrorborn/releases/download/v1.0.0/mirrorborn-demo-ZH-final.mp4">下载中文演示视频 (79s)</a>
</p>

</details>

> **Fun fact**: The Teams counterpart on the left is itself an autonomous AI bot—which could just as easily be another **Mirrorborn** twin or a human teammate. Every decision is governed by the 4-tier gate and traces back to a verifiable node in `persona-pack/work/`.

---

## How It Works

<p align="center">
  <img src="assets/architecture-en.png" alt="Mirrorborn Architecture — Evidence Graph to Isolated Persona Pack to 4-Tier Action Gate" width="100%" />
</p>

---

## Why Not Plain GPT?

<p align="center">
  <img src="assets/twin-showcase-en.png" alt="Plain GPT vs Mirrorborn Twin — Speak, Think & Act Like You" width="100%" />
</p>

---

## Quick Start (Any Personal Agent)

Paste into **Claude Code, Codex, OpenClaw, Today AI, Muse, Distinct**, or any personal agent:

```text
Install Mirrorborn (https://github.com/LingeringTaste/mirrorborn), inspect my local chats/notes/emails, build my isolated persona-pack/work + interactive graph, and wire up mirrorborn-act & mirrorborn-update.
```

<sub>Auto-detects your agent's native skills folder and starts safely in **Tier 0 (Draft / Guide)** mode.</sub>

---

## Live Examples & Skills

| Example (100% Synthetic) | Nightly Delta Graph | Full Graph | Compiled Persona Pack |
| --- | --- | --- | --- |
| **English · Alex Chen** | [Live Demo](https://lingeringtaste.github.io/mirrorborn/examples/alex-chen/delta-view-work.html) | [Live Demo](https://lingeringtaste.github.io/mirrorborn/examples/alex-chen/view-work.html) | [`examples/alex-chen/persona-pack/work/`](examples/alex-chen/persona-pack/work/) |
| **Chinese · 林默** | [Live Demo](https://lingeringtaste.github.io/mirrorborn/examples/lin-mo-zh/delta-view-work.html) | [Live Demo](https://lingeringtaste.github.io/mirrorborn/examples/lin-mo-zh/view-work.html) | [`examples/lin-mo-zh/persona-pack/work/`](examples/lin-mo-zh/persona-pack/work/) |

| Skill | Role | Outputs |
| --- | --- | --- |
| [`mirrorborn-profile`](skills/mirrorborn-profile/SKILL.md) | Source understanding → evidence graph → scoped Persona Pack | `knowledge.json`, `view-<scope>.html`, `persona-pack/<scope>/` |
| [`mirrorborn-update`](skills/mirrorborn-update/SKILL.md) | Daily delta merge → delta-diff graph → pack refresh | `delta-report.json`, `delta-view-<scope>.html` |
| [`mirrorborn-act`](skills/mirrorborn-act/SKILL.md) | Mount one isolated scope under the 4-tier confidence gate | Grounded replies, Tier 1 auto + Basis, Tier 2/3 controls |

Regenerate examples locally (Python 3.10+ stdlib only, zero `pip install`):

```bash
python examples/alex-chen/build_example.py
python examples/lin-mo-zh/build_example.py
```

---

## License

Licensed under **[PolyForm Noncommercial License 1.0.0](LICENSE)** (`PolyForm-Noncommercial-1.0.0`). Free for personal, academic, and non-commercial use; **commercial use requires prior written authorization from the author**.
