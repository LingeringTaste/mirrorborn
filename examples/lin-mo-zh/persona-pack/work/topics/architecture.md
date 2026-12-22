# Topic: architecture

- **林默 · 工程原则**: 核心脚本严格保持 Python 3.10+ 标准库零依赖，不引入重型三方框架 (2026-12-03)
- **林默 · 零耦合生态策略**: 通过 3 个正交 Skill 与一键粘贴引导，让任意 Personal Agent 零耦合接入 (2026-12-11)
- **周扬 · 零依赖流水线**: 维护纯 Python 3.10+ 标准库编译脚本，Windows/macOS 64 项单测 0.4s 全绿 (2026-12-03)
- **陆川 · 编译性能优化**: 将 250+ 节点图谱的域裁剪与 Persona Pack 编译耗时压缩至 120ms 以内 (2026-12-06)
- **韩磊 · 增量回归测试**: 补齐夜间 Delta 增量合并与旧事实归档的自动化回归测试集 (2026-12-09)
- **马骁 · 一步渲染体验**: 将 render_graph_view.py 的 --corpus 设为可选，支持单命令从 knowledge.json 出图 (2026-12-03)
- **沈舟 · 三正交 Skill 架构**: 主导拆分 mirrorborn-profile / update / act 三个正交 Skill，适配任意 Personal Agent (2026-12-11)
- **吴教授 · 证据溯源建议**: 建议所有事实保留原始消息证据与时间窗，避免长期更新静默漂移 (2026-12-16)
- **周扬 · Windows 编码兜底**: 补齐 compile_persona_pack.py 与中文示例脚本在 Windows 控制台的 UTF-8 兼容 (2026-12-21)
