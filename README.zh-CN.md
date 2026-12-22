# Mirrorborn（镜生）

**证据化的个人知识图谱与物理隔离 Persona Pack，让任意 Personal Agent 都能说话像你、思考像你、行为像你。**

[English README](README.md) · [Persona Pack 规范](spec/persona-pack-v1.md) · [4 层置信执行协议](spec/action-policy-v1.md) · [桌面分身接入指南（Freefall + Personal Agent）](docs/desktop-twin-runtime.md)

<p align="center">
  <img src="assets/graph-zh-delta.png" alt="Mirrorborn 多圈层人物关系与夜间增量 Diff 交互图谱（中文）" width="100%" />
</p>

---

## 桌面数字分身实时演示

https://github.com/user-attachments/assets/f490bc9a-cd20-49a3-a4d2-6758b5f68990

<details>
<summary>展开 4 帧高亮分解图与高清视频下载（中文 / English）</summary>

<p align="center">
  <img src="assets/demo-storyboard-zh.png" alt="桌面数字分身实时演示 — 4 层置信门控与个人知识图谱溯源分解图" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/LingeringTaste/mirrorborn/releases/download/v1.0.0/mirrorborn-demo-ZH-final.mp4">下载高清视频（79s · 中文）</a> ·
  <a href="https://github.com/LingeringTaste/mirrorborn/releases/download/v1.0.0/mirrorborn-demo-EN-final.mp4">Download English Demo (67s)</a>
</p>

</details>

> **小彩蛋**：演示左屏的 Teams 对话方本身也是一个自主运行的 AI Bot——它完全可以是另一个 **Mirrorborn** 分身，也可以是真人同事。每一条回复与拦截都受 4 层置信门控约束，并直接溯源到 `persona-pack/work/` 中的真实图谱节点。

---

## 全链路架构

<p align="center">
  <img src="assets/architecture-zh.png" alt="Mirrorborn 全链路架构 — 证据图谱到物理隔离 Persona Pack 与 4 层置信门控" width="100%" />
</p>

---

## 为什么不只是普通 GPT？

<p align="center">
  <img src="assets/twin-showcase-zh.png" alt="普通 GPT vs Mirrorborn 数字分身 — 说话像、思考像、行为像" width="100%" />
</p>

---

## 快速上手（适配任意 Personal Agent）

复制给 **Claude Code / Codex / OpenClaw / Today AI / Muse / Distinct** 等任意 Personal Agent：

```text
安装 Mirrorborn（https://github.com/LingeringTaste/mirrorborn），分析我提供的聊天/笔记/邮件数据，生成隔离的 persona-pack/work 与交互图谱，并配置好 mirrorborn-act 和 mirrorborn-update。
```

<sub>自动探测原生 skills 目录，默认以安全的 **Tier 0（草稿/引导）** 模式启动。</sub>

---

## 在线体验与核心 Skills

| 合成样例（100% 虚构） | 每日增量 Diff 图谱 | 全景关系图谱 | 编译后 Persona Pack |
| --- | --- | --- | --- |
| **中文 · 林默** | [在线体验](https://lingeringtaste.github.io/mirrorborn/examples/lin-mo-zh/delta-view-work.html) | [在线体验](https://lingeringtaste.github.io/mirrorborn/examples/lin-mo-zh/view-work.html) | [`examples/lin-mo-zh/persona-pack/work/`](examples/lin-mo-zh/persona-pack/work/) |
| **英文 · Alex Chen** | [在线体验](https://lingeringtaste.github.io/mirrorborn/examples/alex-chen/delta-view-work.html) | [在线体验](https://lingeringtaste.github.io/mirrorborn/examples/alex-chen/view-work.html) | [`examples/alex-chen/persona-pack/work/`](examples/alex-chen/persona-pack/work/) |

| Skill | 职责 | 核心产出 |
| --- | --- | --- |
| [`mirrorborn-profile`](skills/mirrorborn-profile/SKILL.md) | 理解任意数据源 → 构建证据图谱 → 编译隔离 Persona Pack | `knowledge.json`、`view-<scope>.html`、`persona-pack/<scope>/` |
| [`mirrorborn-update`](skills/mirrorborn-update/SKILL.md) | 合并每日增量 → 增量 Diff 图谱 → 刷新画像包 | `delta-report.json`、`delta-view-<scope>.html` |
| [`mirrorborn-act`](skills/mirrorborn-act/SKILL.md) | 挂载单一隔离域，按 4 层置信门控代答与执行 | 事实溯源代答、Tier 1 自动+依据、Tier 2/3 拦截控制 |

本地一键重跑双语样例（仅依赖 Python 3.10+ 标准库）：

```bash
python examples/lin-mo-zh/build_example.py
python examples/alex-chen/build_example.py
```

---

## 开源协议

采用 **[PolyForm Noncommercial License 1.0.0](LICENSE)**（`PolyForm-Noncommercial-1.0.0`）协议开源。个人学习、学术研究与非商业用途免费使用；**商业部署或产品集成须事先获取作者书面商业授权**。
