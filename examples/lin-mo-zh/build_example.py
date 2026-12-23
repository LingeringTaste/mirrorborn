"""Generate and render a rich, 100% synthetic Chinese multi-circle example (林默 / Lin Mo) using Mirrorborn's real pipeline scripts."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PROFILE_SCRIPTS = REPO / "skills" / "mirrorborn-profile" / "scripts"
UPDATE_SCRIPTS = REPO / "skills" / "mirrorborn-update" / "scripts"


def write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def person(
    pid: str,
    name: str,
    alias: str,
    rel_type: str,
    rel_label: str,
    closeness: str,
    summary: str,
    warmth: int = 3,
    is_owner: bool = False,
    extra: dict | None = None,
) -> dict:
    obj = {
        "id": pid,
        "name": name,
        "display_name": name,
        "aliases": [{"text": alias}],
        "relation_to_owner": [] if is_owner else [{"type": rel_type, "label": rel_label}],
        "closeness": closeness,
        "merged_from": [],
        "accounts": [f"acct_{pid.lower()}" if not is_owner else "linmo"],
        "is_owner": is_owner,
        "summary": summary,
        "warmth": warmth,
    }
    if extra:
        obj.update(extra)
    return obj


def rel(
    cid: str,
    subj: str,
    obj: str,
    pred: str,
    val: str,
    dim: str,
    mid: str,
    quote: str,
    added_in: str | None = None,
) -> dict:
    item = {
        "id": cid,
        "kind": "relation",
        "subject": subj,
        "object": obj,
        "predicate": pred,
        "value": val,
        "dimension": dim,
        "status": "accepted",
        "evidence": [{"message_id": mid, "quote": quote}],
    }
    if added_in:
        item["added_in"] = added_in
    return item


def fact(
    cid: str,
    subj: str,
    pred: str,
    val: str,
    dim: str,
    topic: str,
    at: str,
    mid: str,
    quote: str,
    added_in: str | None = None,
) -> dict:
    item = {
        "id": cid,
        "kind": "fact",
        "subject": subj,
        "predicate": pred,
        "value": val,
        "dimension": dim,
        "topic": topic,
        "time": {"at": at},
        "status": "accepted",
        "evidence": [{"message_id": mid, "quote": quote}],
    }
    if added_in:
        item["added_in"] = added_in
    return item


def main() -> None:
    corpus_dir = HERE / "corpus"
    corpus_dir.mkdir(parents=True, exist_ok=True)

    messages = [
        {"id": "z01", "conversation_id": "c_suxin", "author_id": "acct_p_suxin", "time": "2026-12-01T10:15:00+08:00", "type": "text", "text": "林默，力导向图谱的节点丰富度缩放和双栏卡片间距我改完一版了，你看看顺不顺眼？"},
        {"id": "z02", "conversation_id": "c_suxin", "author_id": "linmo", "time": "2026-12-01T10:17:00+08:00", "type": "text", "text": "清爽多了，左图 46% 右详情 54% 刚好。把增量高亮单按钮和二次点击取消选中保留好就行。"},
        {"id": "z03", "conversation_id": "c_zhou", "author_id": "acct_p_zhou", "time": "2026-12-03T14:20:00+08:00", "type": "text", "text": "纯 Python 3.10 标准库零依赖脚本在 Windows 和 macOS 上 64 个单测全绿，0.4 秒跑完。"},
        {"id": "z04", "conversation_id": "c_zhou", "author_id": "linmo", "time": "2026-12-03T14:22:00+08:00", "type": "text", "text": "稳，坚持零依赖，千万别引入重框架。"},
        {"id": "z05", "conversation_id": "c_core", "author_id": "acct_p_chen", "time": "2026-12-05T11:30:00+08:00", "type": "text", "text": "Tier 3 硬拦截规则已经锁死：密码管理器、支付结账页、系统提权框与破坏性删除命令一律拒绝执行。"},
        {"id": "z06", "conversation_id": "c_core", "author_id": "linmo", "time": "2026-12-05T11:33:00+08:00", "type": "text", "text": "好，release_check.py 也要对任何本地路径、私人邮箱和密钥 fail-closed。"},
        {"id": "z07", "conversation_id": "c_core", "author_id": "acct_p_lu", "time": "2026-12-06T16:40:00+08:00", "type": "text", "text": "250+ 节点图谱的域裁剪和 Persona Pack 编译压到了 120ms 以内。"},
        {"id": "z08", "conversation_id": "c_core", "author_id": "acct_p_xie", "time": "2026-12-07T15:10:00+08:00", "type": "text", "text": "调优了径向斥力和 AABB 标签防遮挡算法，50 人多圈层密集群集也不糊字。"},
        {"id": "z09", "conversation_id": "c_core", "author_id": "acct_p_wen", "time": "2026-12-08T10:30:00+08:00", "type": "text", "text": "corpus-v1、persona-pack-v1 和 action-policy-v1 三份规范文档都定稿了。"},
        {"id": "z10", "conversation_id": "c_core", "author_id": "acct_p_han", "time": "2026-12-09T14:00:00+08:00", "type": "text", "text": "补齐了夜间 Delta 增量合并与旧事实归档的回归测试集。"},
        {"id": "z11", "conversation_id": "c_prod", "author_id": "acct_p_shen", "time": "2026-12-11T09:50:00+08:00", "type": "text", "text": "开源版本拆成 3 个正交 skill：mirrorborn-profile、mirrorborn-update、mirrorborn-act，再加上一键粘贴安装 prompt。"},
        {"id": "z12", "conversation_id": "c_prod", "author_id": "linmo", "time": "2026-12-11T09:52:00+08:00", "type": "text", "text": "对，这样任何 personal agent 都能自己下载配好，不用耦合内部目录。"},
        {"id": "z13", "conversation_id": "c_prod", "author_id": "acct_p_liny", "time": "2026-12-12T11:20:00+08:00", "type": "text", "text": "v1 发布前确认下：中英文两套高密度合成图谱、3 个 skill、外加一键安装引导都齐了吗？"},
        {"id": "z14", "conversation_id": "c_prod", "author_id": "linmo", "time": "2026-12-12T11:24:00+08:00", "type": "text", "text": "把截图嵌进 README，release_check 零告警就可以发。"},
        {"id": "z15", "conversation_id": "c_adv", "author_id": "acct_p_gu", "time": "2026-12-14T15:00:00+08:00", "type": "text", "text": "工作画像和私人画像一定要物理分目录隔离，千万别只靠 prompt 叮嘱。"},
        {"id": "z16", "conversation_id": "c_adv", "author_id": "acct_p_he", "time": "2026-12-15T16:10:00+08:00", "type": "text", "text": "个人免费但商用需授权的话，直接用 PolyForm Noncommercial 1.0.0 最规范。"},
        {"id": "z17", "conversation_id": "c_adv", "author_id": "acct_p_zheng", "time": "2026-12-15T19:00:00+08:00", "type": "text", "text": "4 层渐进置信门禁（引导 -> 习惯自动 -> 挂起确认 -> 硬拦截）能显著提升用户对数字分身的信任。"},
        {"id": "z18", "conversation_id": "c_adv", "author_id": "acct_p_wu", "time": "2026-12-16T10:15:00+08:00", "type": "text", "text": "所有事实保留原始消息证据与时间窗，能避免画像在长期更新中静默漂移。"},
        {"id": "z19", "conversation_id": "c_part", "author_id": "acct_p_tang", "time": "2026-12-17T13:15:00+08:00", "type": "text", "text": "Today AI 已经可以直接挂载 persona-pack/work/ 只读 Markdown 目录了。"},
        {"id": "z20", "conversation_id": "c_part", "author_id": "acct_p_xu", "time": "2026-12-17T17:00:00+08:00", "type": "text", "text": "在飞书和 Telegram 测了 mirrorborn-act 的 Tier 0 起草模式，语气和本人几乎一致。"},
        {"id": "z21", "conversation_id": "c_part", "author_id": "acct_p_du", "time": "2026-12-18T11:10:00+08:00", "type": "text", "text": "Muse Agent 首次挂载 CORE.md 和 people/*.md 一次跑通。"},
        {"id": "z22", "conversation_id": "c_part", "author_id": "acct_p_jiang", "time": "2026-12-18T14:30:00+08:00", "type": "text", "text": "Distinct 个人助理已经把每晚 mirrorborn-update 接进原生定时任务了。"},
        {"id": "z23", "conversation_id": "c_part", "author_id": "acct_p_peng", "time": "2026-12-18T16:20:00+08:00", "type": "text", "text": "OpenClaw 网关直接读取 action-policy.md 来触发 Tier 2 强提醒审批。"},
        {"id": "z24", "conversation_id": "c_oss", "author_id": "acct_p_ye", "time": "2026-12-19T11:00:00+08:00", "type": "text", "text": "Agent-as-Adapter Phase 0 思路很赞，不用再写死微信或某个 IM 的导出器了。"},
        {"id": "z25", "conversation_id": "c_oss", "author_id": "acct_p_gao", "time": "2026-12-19T15:30:00+08:00", "type": "text", "text": "在 Claude Code 和 Codex 里实测了一键粘贴自适配安装 prompt，一次成功。"},
        {"id": "z26", "conversation_id": "c_oss", "author_id": "acct_p_yan", "time": "2026-12-19T18:20:00+08:00", "type": "text", "text": "补充了 Obsidian 笔记库和会议纪要接入 Phase 0 的实践模板。"},
        {"id": "z27", "conversation_id": "c_fam", "author_id": "acct_p_linxi", "time": "2026-12-19T21:10:00+08:00", "type": "text", "text": "哥，元旦回家吃饭机票买好了吗？妈刚问我呢。"},
        {"id": "z28", "conversation_id": "c_fam", "author_id": "linmo", "time": "2026-12-19T21:12:00+08:00", "type": "text", "text": "买好了，30 号晚上到家。"},
        # Delta D20261221
        {"id": "z29", "conversation_id": "c_prod", "author_id": "acct_p_bai", "time": "2026-12-21T09:10:00+08:00", "type": "text", "text": "林默好！我来协助制作 60 秒交互图谱与 Persona Pack 开源展示视频。"},
        {"id": "z30", "conversation_id": "c_prod", "author_id": "linmo", "time": "2026-12-21T09:12:00+08:00", "type": "text", "text": "欢迎白露！重点展示多圈层力导向图谱、点击展开证据卡和夜间 Delta 高亮视图。"},
        {"id": "z31", "conversation_id": "c_suxin", "author_id": "acct_p_suxin", "time": "2026-12-21T09:25:00+08:00", "type": "text", "text": "新版翡翠绿（新增）与琥珀黄（更新）胶囊标签和高分 README 预览图都导出了。"},
        {"id": "z32", "conversation_id": "c_part", "author_id": "acct_p_fang", "time": "2026-12-21T09:40:00+08:00", "type": "text", "text": "本地 5090 跑 Ollama + Mirrorborn Persona Pack 首字延迟很低，纯离线可用。"},
        {"id": "z33", "conversation_id": "c_oss", "author_id": "acct_p_song", "time": "2026-12-21T10:05:00+08:00", "type": "text", "text": "看到新的 50 人中文多圈层图谱和二次点击取消选中，比黑盒向量库直观太多了。"},
        {"id": "z34", "conversation_id": "c_part", "author_id": "acct_p_qiao", "time": "2026-12-21T10:20:00+08:00", "type": "text", "text": "正在规划 Mirrorborn v1.1 的 macOS 语音+桌面端 Agent 联动原型。"},
        {"id": "z35", "conversation_id": "c_oss", "author_id": "acct_p_cheng", "time": "2026-12-21T10:30:00+08:00", "type": "text", "text": "提了一个 GitHub Pages 一键发布在线交互图谱的 Actions 模板。"},
        {"id": "z36", "conversation_id": "c_adv", "author_id": "acct_p_shi", "time": "2026-12-21T10:45:00+08:00", "type": "text", "text": "写了篇评述文章，认可按域物理分目录隔离是个人 Agent 隐私落地的实用范式。"},
    ]
    (corpus_dir / "messages.jsonl").write_text(
        "\n".join(json.dumps(m, ensure_ascii=False) for m in messages) + "\n",
        encoding="utf-8",
    )

    people_list = [
        # Owner
        person(
            "P_LINMO", "林默", "林默", "", "", "owner",
            "Mirrorborn 发起人与技术负责人。偏好纯 Python 标准库零依赖工具、一两句话直奔重点的沟通风格，坚持可审查的证据图谱与工作域/私人域物理隔离。",
            warmth=4, is_owner=True, extra={
                "life_sources": {
                    "routines": [
                        {"id": "rt1", "title": "上午深度编码时段（09:00–11:30）", "summary": "优先处理架构与核心代码，日常沟通偏好异步文字而非临时拉会。", "evidence": [{"message_id": "z02", "quote": "清爽多了，左图 46% 右详情 54% 刚好。"}]},
                        {"id": "rt2", "title": "每晚复盘增量图谱 Diff", "summary": "下班前浏览 delta-view-work.html，确认当天自动沉淀的新节点与新事实。", "evidence": [{"message_id": "z02", "quote": "把增量高亮单按钮和二次点击取消选中保留好就行。"}]},
                        {"id": "rt3", "title": "周四生态伙伴同步", "summary": "与 Today AI、Muse、Distinct、OpenClaw 维护者对齐 Persona Pack 兼容规范。", "evidence": [{"message_id": "z19", "quote": "Today AI 已经可以直接挂载 persona-pack/work/"}]},
                        {"id": "rt4", "title": "周五零依赖与隐私门禁检查", "summary": "每次打 tag 前运行 release_check.py 与跨平台标准库单测。", "evidence": [{"message_id": "z06", "quote": "release_check.py 也要对任何本地路径、私人邮箱和密钥 fail-closed。"}]},
                    ],
                    "threads": [
                        {"id": "th1", "title": "Mirrorborn v1.0 开源发布", "summary": "交付 3 个正交 Skill、中英文高密度力导向图谱与一键粘贴安装 Prompt。", "evidence": [{"message_id": "z14", "quote": "把截图嵌进 README，release_check 零告警就可以发。"}]},
                        {"id": "th2", "title": "60 秒图谱与 Persona Pack 展示视频", "summary": "与白露、苏昕合作制作多圈层力导向图谱与夜间 Delta 视图演示。", "evidence": [{"message_id": "z30", "quote": "重点展示多圈层力导向图谱、点击展开证据卡和夜间 Delta 高亮视图。"}]},
                        {"id": "th3", "title": "多 Personal Agent 生态零耦合挂载", "summary": "验证 Today AI、Muse、Distinct、Claude Code、Codex 直接挂载只读 Markdown 目录。", "evidence": [{"message_id": "z21", "quote": "Muse Agent 首次挂载 CORE.md 和 people/*.md 一次跑通。"}]},
                        {"id": "th4", "title": "v1.1 macOS 桌面 Agent 联动探索", "summary": "v1 发布后探索 macOS 语音+屏幕桌面 Agent 与 4 层 action-policy.md 联动。", "evidence": [{"message_id": "z34", "quote": "规划 Mirrorborn v1.1 的 macOS 语音+桌面端 Agent 联动原型。"}]},
                    ],
                    "commitments": [
                        {"id": "cm1", "title": "商用授权统一对接", "summary": "开源采用 PolyForm Noncommercial 1.0.0，企业商用授权统一通过邮箱对接。", "evidence": [{"message_id": "z16", "quote": "个人免费但商用需授权的话，直接用 PolyForm Noncommercial 1.0.0 最规范。"}]},
                        {"id": "cm2", "title": "v0.2 留出集评测基准开源", "summary": "v1 发布后联合王语开源语音风格还原度与增量合并评测集。", "evidence": [{"message_id": "z10", "quote": "补齐了夜间 Delta 增量合并与旧事实归档的回归测试集。"}]},
                        {"id": "cm3", "title": "元旦返乡团圆饭", "summary": "12 月 30 日晚间航班回家过元旦（私人域，工作域已隔离）。", "evidence": [{"message_id": "z28", "quote": "买好了，30 号晚上到家。"}]},
                    ],
                }
            },
        ),
        # 圈层 1：核心研发与设计 (12 人)
        person("P_SUXIN", "苏昕", "苏昕", "同事", "设计负责人", "close", "负责 Mirrorborn 力导向图谱、双语自适应 UI、编辑感配色与增量 Diff 视觉体系。", warmth=4),
        person("P_ZHOU", "周扬", "周扬", "同事", "基础架构", "close", "负责纯 Python 标准库流水线、跨平台 UTF-8 兼容与 64 项单元测试。", warmth=4),
        person("P_CHEN", "陈序", "陈序", "同事", "安全工程师", "close", "负责 Tier 3 硬拦截规则、威胁建模与 release_check.py 发布前隐私门禁。", warmth=3),
        person("P_LU", "陆川", "陆川", "同事", "编译引擎", "regular", "负责域裁剪投影与 Persona Pack 编译性能优化，支持 250+ 节点毫秒级编译。", warmth=3),
        person("P_WANG", "王语", "王语", "同事", "评测工程", "regular", "负责 v0.2 留出集评测基准与分身语气风格还原度指标。", warmth=3),
        person("P_XIE", "谢明", "谢明", "同事", "图谱物理", "regular", "负责力导向径向聚类斥力、节点丰富度缩放与 AABB 防遮挡算法。", warmth=4),
        person("P_WEN", "温晴", "温晴", "同事", "规范文档", "regular", "负责 corpus-v1、persona-pack-v1 与 action-policy-v1 技术规范撰写。", warmth=4),
        person("P_HAN", "韩磊", "韩磊", "同事", "质量工程", "regular", "负责夜间 Delta 增量合并、冲突裁决与旧事实归档回归测试集。", warmth=3),
        person("P_LINN", "林宁", "林宁", "同事", "视觉设计", "regular", "负责双语排版字号体系、胶囊增量标签与高分 README 展示截图。", warmth=4),
        person("P_MA", "马骁", "马骁", "同事", "CLI 体验", "regular", "负责一步渲染脚本、免安装体验与 Windows/macOS 命令行易用性。", warmth=3),
        person("P_ZHU", "朱迪", "朱迪", "同事", "前端交互", "regular", "负责 graph_view.html 弹窗阅读卡、搜索过滤与中英文瞬时重绘。", warmth=4),
        person("P_BAI", "白露", "白露", "同事", "开发者关系", "regular", "新加入协助制作 60 秒交互图谱与 Persona Pack 开源展示视频。", warmth=4),

        # 圈层 2：产品与管理 (5 人)
        person("P_SHEN", "沈舟", "沈舟", "管理", "联合创始人", "close", "主导 3 正交 Skill 模块化架构与开放生态战略定位。", warmth=4),
        person("P_LINY", "林悦", "林悦", "管理", "产品经理", "close", "负责 v1.0 开源节奏、设计伙伴试点与场景优先级。", warmth=3),
        person("P_QIN", "秦岚", "秦岚", "管理", "运营负责人", "regular", "负责商用授权流程对接与开源社区日常运作。", warmth=3),
        person("P_DENG", "邓凯", "邓凯", "管理", "增长与传播", "regular", "负责开源发布叙事、README 传播结构与开发者社区推广。", warmth=3),
        person("P_KANG", "康宁", "康宁", "管理", "生态合作", "regular", "统筹各大 Personal Agent 运行时的兼容试点与联合发布。", warmth=3),

        # 圈层 3：外部生态伙伴 (10 人)
        person("P_TANG", "唐宁", "唐宁", "合作", "Today AI 生态", "close", "推动 Today AI 直接挂载 Mirrorborn Persona Pack 只读 Markdown 目录。", warmth=4),
        person("P_DU", "杜衡", "杜衡", "合作", "Muse 引擎", "regular", "验证 Muse Agent 零改造加载 CORE.md 与 people/*.md 人物卡。", warmth=4),
        person("P_JIANG", "姜岚", "姜岚", "合作", "Distinct 架构", "regular", "将每晚 mirrorborn-update 接入 Distinct 原生定时调度器。", warmth=3),
        person("P_PENG", "彭越", "彭越", "合作", "OpenClaw 核心", "regular", "在 OpenClaw 网关读取 action-policy.md 实现 Tier 2 强提醒审批。", warmth=4),
        person("P_XU", "许墨", "许墨", "合作", "IM 设计伙伴", "regular", "在飞书与 Telegram 实测 mirrorborn-act Tier 0 起草与语气还原。", warmth=3),
        person("P_ZHAO", "赵明", "赵明", "合作", "企业试点", "regular", "企业研发总监，正在洽谈 v1.0 发布后的团队商用授权。", warmth=2),
        person("P_FANG", "方舟", "方舟", "合作", "本地模型伙伴", "regular", "在本地 RTX 5090 实测 Ollama + Persona Pack 纯离线低延迟运行。", warmth=3),
        person("P_QIAO", "乔安", "乔安", "合作", "macOS 桌面伙伴", "regular", "探索 v1.1 的 macOS 语音+桌面 Agent 与 4 层置信协议联动。", warmth=4),
        person("P_SUN", "孙远", "孙远", "合作", "日历桥接伙伴", "regular", "构建只读空闲时段查询工具，支撑 Tier 1 日程约会类自动回复。", warmth=3),
        person("P_WEI", "魏然", "魏然", "合作", "Notion 适配", "regular", "试点用 Phase 0 动态理解 Notion 工作区与周会纪要导出。", warmth=3),

        # 圈层 4：学术与专业顾问 (6 人)
        person("P_GU", "顾言", "顾言", "顾问", "隐私架构顾问", "close", "强调按授权域物理分目录隔离，避免单靠提示词约束导致越界。", warmth=3),
        person("P_HE", "何清", "何清", "顾问", "开源法务顾问", "regular", "协助选定 PolyForm Noncommercial 1.0.0 协议与商用授权条款。", warmth=3),
        person("P_ZHENG", "郑教授", "郑教授", "顾问", "人机交互顾问", "regular", "研究 4 层渐进自治与可视化证据链如何提升用户对数字分身的信任。", warmth=3),
        person("P_WU", "吴教授", "吴教授", "顾问", "知识图谱顾问", "regular", "指导只追加证据记录与时间窗建模，防止画像长期漂移。", warmth=3),
        person("P_YAO", "姚博士", "姚博士", "顾问", "语气建模顾问", "regular", "建议通过实时采样近期本人发言替代静态形容词来还原真实语气。", warmth=4),
        person("P_SHI", "施博士", "施博士", "顾问", "AI 安全政策", "regular", "撰写评述认可物理按域隔离是个人 Agent 隐私落地的实用范式。", warmth=3),

        # 圈层 5：开源社区贡献者 (10 人)
        person("P_YE", "叶青", "叶青", "社区", "开源维护者", "close", "深度参与评审 Agent-as-Adapter Phase 0 数据自适配规范。", warmth=4),
        person("P_GAO", "高远", "高远", "社区", "Skill 作者", "close", "在 Claude Code 与 Codex 中验证了一键粘贴自适配安装 prompt。", warmth=4),
        person("P_YAN", "严峻", "严峻", "社区", "Obsidian 作者", "regular", "贡献了 Obsidian 双链笔记与会议纪要接入 Phase 0 的实践配方。", warmth=4),
        person("P_LIANG", "梁夏", "梁夏", "社区", "双语排版评审", "regular", "在 Safari/Chrome/Edge 上排查中文字体渲染与零换行标签间距。", warmth=4),
        person("P_CHENG", "程昱", "程昱", "社区", "CI 贡献者", "regular", "提交了 GitHub Pages 一键发布在线交互图谱的 Actions 模板。", warmth=3),
        person("P_TIAN", "田野", "田野", "社区", "本地索引贡献", "regular", "探索万级消息语料的本地快速索引基准测试。", warmth=3),
        person("P_MO", "莫凡", "莫凡", "社区", "提示词贡献者", "regular", "优化了移动端 Tier 2 高优先级审批卡片的摘要结构。", warmth=3),
        person("P_SHENY", "沈悠", "沈悠", "社区", "可视化爱好者", "regular", "建议了暖灰编辑感底色、缩放适配快捷键与脉冲选中动效。", warmth=4),
        person("P_FAN", "范哲", "范哲", "社区", "离线自托管", "regular", "验证了完全断网环境下的纯静态离线 HTML 图谱渲染。", warmth=3),
        person("P_LUO", "罗茜", "罗茜", "社区", "播客主理人", "regular", "技术播客主理人，约访「可审查数字分身与个人记忆图谱」专题。", warmth=4),

        # 圈层 6：业界旧友与校友 (5 人)
        person("P_SONG", "宋知", "宋知", "朋友", "前同事", "regular", "体验新版 50 人中文多圈层图谱并反馈了大量细节优化建议。", warmth=4),
        person("P_ZHANG", "张策", "张策", "朋友", "创业校友", "regular", "用自己的创始人笔记试跑了图谱，认为比向量库透明得多。", warmth=4),
        person("P_YU", "余曼", "余曼", "朋友", "设计老友", "regular", "帮忙评审了右侧紧凑标题行与点击弹窗阅读卡的信息密度。", warmth=4),
        person("P_CAI", "蔡明", "蔡明", "朋友", "技术天使", "regular", "交流开源非商用协议与企业级私有化部署的商业化边界。", warmth=3),
        person("P_REN", "任飞", "任飞", "朋友", "资深架构师", "regular", "对比了 Markdown Persona Pack 与传统 RAG 记忆的长期维护成本。", warmth=4),

        # 私人圈（在 work scope 中物理裁剪！）
        person("P_LINXI", "林溪", "小溪", "家人", "妹妹", "inner", "林默的妹妹（私人家庭圈，工作域不可见）。", warmth=5),
        person("P_MOM", "林母", "妈妈", "家人", "母亲", "inner", "林默的母亲（私人家庭圈，工作域不可见）。", warmth=5),
        person("P_LIU", "刘洋", "刘洋", "朋友", "大学室友", "close", "大学室友，约了一月中旬崇礼滑雪（私人圈，工作域不可见）。", warmth=5),
        person("P_ZHOU2", "周敏", "周敏", "朋友", "羽毛球球友", "close", "周末固定羽毛球搭子（私人圈，工作域不可见）。", warmth=4),
    ]

    accounts = {
        p["accounts"][0]: {
            "nick": p["name"],
            "remark": p["name"],
            "alias": p["aliases"][0]["text"],
        }
        for p in people_list
    }
    directory = {
        "owner": "linmo",
        "conversations": {
            "c_suxin": {"id": "c_suxin", "title": "苏昕", "kind": "direct", "messages": 3, "owner_messages": 1, "first": "2026-12-01T10:15:00+08:00", "last": "2026-12-21T09:25:00+08:00", "members": ["linmo", "acct_p_suxin"]},
            "c_zhou": {"id": "c_zhou", "title": "周扬", "kind": "direct", "messages": 2, "owner_messages": 1, "first": "2026-12-03T14:20:00+08:00", "last": "2026-12-03T14:22:00+08:00", "members": ["linmo", "acct_p_zhou"]},
            "c_core": {"id": "c_core", "title": "Mirrorborn 核心研发群", "kind": "group", "messages": 6, "owner_messages": 1, "first": "2026-12-05T11:30:00+08:00", "last": "2026-12-09T14:00:00+08:00", "members": ["linmo", "acct_p_chen", "acct_p_lu", "acct_p_wang", "acct_p_xie", "acct_p_wen", "acct_p_han", "acct_p_linn", "acct_p_ma", "acct_p_zhu"]},
            "c_prod": {"id": "c_prod", "title": "开源发布协同", "kind": "group", "messages": 6, "owner_messages": 3, "first": "2026-12-11T09:50:00+08:00", "last": "2026-12-21T09:12:00+08:00", "members": ["linmo", "acct_p_shen", "acct_p_liny", "acct_p_qin", "acct_p_deng", "acct_p_kang", "acct_p_bai"]},
            "c_adv": {"id": "c_adv", "title": "顾问交流群", "kind": "group", "messages": 5, "owner_messages": 0, "first": "2026-12-14T15:00:00+08:00", "last": "2026-12-21T10:45:00+08:00", "members": ["linmo", "acct_p_gu", "acct_p_he", "acct_p_zheng", "acct_p_wu", "acct_p_yao", "acct_p_shi"]},
            "c_part": {"id": "c_part", "title": "生态合作伙伴", "kind": "group", "messages": 7, "owner_messages": 0, "first": "2026-12-17T13:15:00+08:00", "last": "2026-12-21T10:20:00+08:00", "members": ["linmo", "acct_p_tang", "acct_p_du", "acct_p_jiang", "acct_p_peng", "acct_p_xu", "acct_p_zhao", "acct_p_fang", "acct_p_qiao", "acct_p_sun", "acct_p_wei"]},
            "c_oss": {"id": "c_oss", "title": "开源社区讨论", "kind": "group", "messages": 5, "owner_messages": 0, "first": "2026-12-19T11:00:00+08:00", "last": "2026-12-21T10:30:00+08:00", "members": ["linmo", "acct_p_ye", "acct_p_gao", "acct_p_yan", "acct_p_liang", "acct_p_cheng", "acct_p_tian", "acct_p_mo", "acct_p_sheny", "acct_p_fan", "acct_p_luo", "acct_p_song"]},
            "c_fam": {"id": "c_fam", "title": "家人群", "kind": "group", "messages": 2, "owner_messages": 1, "first": "2026-12-19T21:10:00+08:00", "last": "2026-12-19T21:12:00+08:00", "members": ["linmo", "acct_p_linxi", "acct_p_mom"]},
        },
        "accounts": accounts,
    }
    write_json(corpus_dir / "directory.json", directory)
    write_json(corpus_dir / "manifest.json", {
        "adapter": "synthetic-zh-example-v2",
        "created_at": "2026-12-21T10:50:00+08:00",
        "window": {"start": "2026-12-01T00:00:00+08:00", "end": "2026-12-21T10:50:00+08:00"},
        "counts": {"conversations": 8, "messages": len(messages), "owner_messages": 7},
        "notes": "100% 合成中文多圈层高密度示例语料（林默，50+ 节点）。",
    })

    claims: list[dict] = [
        # --- 核心直连关系 ---
        rel("ZR01", "P_LINMO", "P_SUXIN", "同事", "设计负责人，主导图谱与双语 UI", "工作与职业", "z01", "力导向图谱的节点丰富度缩放和双栏卡片间距"),
        rel("ZR02", "P_LINMO", "P_ZHOU", "同事", "基础架构与零依赖流水线", "工作与职业", "z03", "纯 Python 3.10 标准库零依赖脚本"),
        rel("ZR03", "P_LINMO", "P_CHEN", "同事", "安全与隐私门禁负责人", "工作与职业", "z05", "Tier 3 硬拦截规则已经锁死"),
        rel("ZR04", "P_LINMO", "P_LU", "同事", "编译引擎工程师", "工作与职业", "z07", "250+ 节点图谱的域裁剪和 Persona Pack 编译压到了 120ms 以内"),
        rel("ZR05", "P_LINMO", "P_WANG", "同事", "评测工程负责人", "工作与职业", "z10", "回归测试集"),
        rel("ZR06", "P_LINMO", "P_XIE", "同事", "图谱物理与防遮挡算法", "工作与职业", "z08", "调优了径向斥力和 AABB 标签防遮挡算法"),
        rel("ZR07", "P_LINMO", "P_WEN", "同事", "规范文档负责人", "工作与职业", "z09", "三份规范文档都定稿了"),
        rel("ZR08", "P_LINMO", "P_ZHU", "同事", "前端交互与弹窗阅读卡", "工作与职业", "z02", "把增量高亮单按钮和二次点击取消选中保留好"),
        rel("ZR09", "P_LINMO", "P_SHEN", "管理", "联合创始人", "工作与职业", "z11", "开源版本拆成 3 个正交 skill"),
        rel("ZR10", "P_LINMO", "P_LINY", "管理", "产品经理", "工作与职业", "z13", "中英文两套高密度合成图谱"),
        rel("ZR11", "P_LINMO", "P_QIN", "管理", "运营与商用授权对接", "工作与职业", "z16", "商用需授权"),
        rel("ZR12", "P_LINMO", "P_DENG", "管理", "增长与社区传播", "工作与职业", "z14", "把截图嵌进 README"),
        rel("ZR13", "P_LINMO", "P_KANG", "管理", "生态合作负责人", "工作与职业", "z19", "Today AI 已经可以直接挂载"),
        rel("ZR14", "P_LINMO", "P_GU", "顾问", "隐私隔离架构顾问", "工作与职业", "z15", "工作画像和私人画像一定要物理分目录隔离"),
        rel("ZR15", "P_LINMO", "P_HE", "顾问", "开源法务顾问", "工作与职业", "z16", "直接用 PolyForm Noncommercial 1.0.0 最规范"),
        rel("ZR16", "P_LINMO", "P_ZHENG", "顾问", "人机交互研究顾问", "工作与职业", "z17", "4 层渐进置信门禁"),
        rel("ZR17", "P_LINMO", "P_WU", "顾问", "知识图谱研究顾问", "工作与职业", "z18", "所有事实保留原始消息证据与时间窗"),
        rel("ZR18", "P_LINMO", "P_YAO", "顾问", "语气建模顾问", "工作与职业", "z20", "语气和本人几乎一致"),
        rel("ZR19", "P_LINMO", "P_TANG", "合作", "Today AI 生态负责人", "工作与职业", "z19", "Today AI 已经可以直接挂载 persona-pack/work/"),
        rel("ZR20", "P_LINMO", "P_DU", "合作", "Muse 运行时负责人", "工作与职业", "z21", "Muse Agent 首次挂载 CORE.md 和 people/*.md 一次跑通"),
        rel("ZR21", "P_LINMO", "P_JIANG", "合作", "Distinct 个人助理架构师", "工作与职业", "z22", "把每晚 mirrorborn-update 接进原生定时任务"),
        rel("ZR22", "P_LINMO", "P_PENG", "合作", "OpenClaw 核心维护者", "工作与职业", "z23", "直接读取 action-policy.md 来触发 Tier 2 强提醒审批"),
        rel("ZR23", "P_LINMO", "P_XU", "合作", "IM 设计伙伴", "工作与职业", "z20", "在飞书和 Telegram 测了 mirrorborn-act"),
        rel("ZR24", "P_LINMO", "P_ZHAO", "合作", "企业试点负责人", "工作与职业", "z16", "商用需授权"),
        rel("ZR25", "P_LINMO", "P_YE", "社区", "开源维护者", "工作与职业", "z24", "Agent-as-Adapter Phase 0 思路很赞"),
        rel("ZR26", "P_LINMO", "P_GAO", "社区", "Agent Skill 作者", "工作与职业", "z25", "一键粘贴自适配安装 prompt"),
        rel("ZR27", "P_LINMO", "P_YAN", "社区", "Obsidian 生态作者", "工作与职业", "z26", "Obsidian 笔记库和会议纪要接入 Phase 0"),
        rel("ZR28", "P_LINMO", "P_ZHANG", "朋友", "创业校友", "工作与职业", "z33", "比黑盒向量库直观太多了"),
        rel("ZR29", "P_LINMO", "P_CAI", "朋友", "技术天使老友", "工作与职业", "z16", "PolyForm Noncommercial 1.0.0"),
        rel("ZR30", "P_LINMO", "P_REN", "朋友", "资深架构师老友", "工作与职业", "z33", "比黑盒向量库直观太多了"),

        # 私人关系（将被 work scope 裁剪）
        rel("ZR31", "P_LINMO", "P_LINXI", "家人", "妹妹", "家庭与生活", "z27", "哥，元旦回家吃饭机票买好了吗？"),
        rel("ZR32", "P_LINMO", "P_MOM", "家人", "母亲", "家庭与生活", "z27", "妈刚问我呢"),
        rel("ZR33", "P_LINMO", "P_LIU", "朋友", "大学室友", "家庭与生活", "z27", "私人圈"),
        rel("ZR34", "P_LINMO", "P_ZHOU2", "朋友", "羽毛球球友", "家庭与生活", "z27", "私人圈"),
        rel("ZR35", "P_LINXI", "P_MOM", "家人", "母女", "家庭与生活", "z27", "妈刚问我呢"),

        # --- 圈内与跨圈二度互联边（形成真实簇团结构）---
        # 核心研发与设计簇
        rel("ZR36", "P_SUXIN", "P_ZHU", "协作", "共同打磨双栏图谱与弹窗阅读卡", "工作与职业", "z01", "双栏卡片间距"),
        rel("ZR37", "P_SUXIN", "P_XIE", "协作", "联调力导向物理参数与防遮挡标签", "工作与职业", "z08", "50 人多圈层密集群集也不糊字"),
        rel("ZR38", "P_SUXIN", "P_LINN", "协作", "制定编辑感色彩体系与胶囊增量徽章", "工作与职业", "z31", "翡翠绿（新增）与琥珀黄（更新）胶囊标签"),
        rel("ZR39", "P_ZHU", "P_XIE", "协作", "画布点击命中与力导向布局同步", "工作与职业", "z08", "调优了径向斥力和 AABB 标签防遮挡算法"),
        rel("ZR40", "P_ZHU", "P_LINN", "协作", "字号层级与高对比排版规范", "工作与职业", "z31", "高分 README 预览图"),
        rel("ZR41", "P_ZHOU", "P_CHEN", "协作", "共同维护 CI 与 release_check 隐私门禁", "工作与职业", "z06", "release_check.py 也要对任何本地路径、私人邮箱和密钥 fail-closed"),
        rel("ZR42", "P_ZHOU", "P_LU", "协作", "零依赖编译速度与 Windows UTF-8 兼容", "工作与职业", "z07", "编译压到了 120ms 以内"),
        rel("ZR43", "P_ZHOU", "P_HAN", "协作", "Delta 合并与归档自动化回归测试", "工作与职业", "z10", "夜间 Delta 增量合并与旧事实归档"),
        rel("ZR44", "P_ZHOU", "P_MA", "协作", "一步渲染 CLI 与免安装工作流", "工作与职业", "z03", "纯 Python 3.10 标准库零依赖脚本"),
        rel("ZR45", "P_LU", "P_HAN", "协作", "增量更新状态机边界测试", "工作与职业", "z10", "回归测试集"),
        rel("ZR46", "P_LU", "P_WANG", "协作", "共享语料格式用于 v0.2 评测集", "工作与职业", "z07", "Persona Pack 编译"),
        rel("ZR47", "P_WEN", "P_MA", "协作", "规范文档中的可复制命令示例", "工作与职业", "z09", "三份规范文档都定稿了"),
        rel("ZR48", "P_WEN", "P_CHEN", "协作", "梳理 Tier 0–3 安全门禁细则", "工作与职业", "z05", "Tier 3 硬拦截规则已经锁死"),
        rel("ZR49", "P_SUXIN", "P_YU", "朋友", "交流右侧紧凑标题行与弹窗信息密度", "工作与职业", "z01", "双栏卡片间距"),

        # 产品与管理簇
        rel("ZR50", "P_SHEN", "P_LINY", "协作", "v1.0 发布范围与 3 正交 Skill 定位", "工作与职业", "z11", "开源版本拆成 3 个正交 skill"),
        rel("ZR51", "P_LINY", "P_DENG", "协作", "开源发布叙事与 README 视觉结构", "工作与职业", "z14", "把截图嵌进 README"),
        rel("ZR52", "P_LINY", "P_KANG", "协作", "生态试点排期与上线协同", "工作与职业", "z13", "中英文两套高密度合成图谱"),
        rel("ZR53", "P_QIN", "P_HE", "顾问", "PolyForm 非商用协议与商用授权模板", "工作与职业", "z16", "PolyForm Noncommercial 1.0.0"),
        rel("ZR54", "P_QIN", "P_ZHAO", "商务", "企业团队商用授权对接", "工作与职业", "z16", "商用需授权"),
        rel("ZR55", "P_KANG", "P_TANG", "协作", "Today AI 挂载 Persona Pack 试点", "工作与职业", "z19", "Today AI 已经可以直接挂载"),
        rel("ZR56", "P_KANG", "P_DU", "协作", "Muse 运行时兼容验证", "工作与职业", "z21", "Muse Agent 首次挂载"),
        rel("ZR57", "P_KANG", "P_JIANG", "协作", "Distinct 定时增量更新试点", "工作与职业", "z22", "接进原生定时任务"),
        rel("ZR58", "P_DENG", "P_LUO", "协作", "安排技术播客专题访谈", "工作与职业", "z14", "开源发布"),

        # 生态伙伴簇
        rel("ZR59", "P_TANG", "P_DU", "合作", "共同反馈只读 Markdown 目录规范", "工作与职业", "z21", "CORE.md 和 people/*.md"),
        rel("ZR60", "P_PENG", "P_XU", "协作", "飞书/Telegram Tier 0 起草与 Tier 2 审批联调", "工作与职业", "z23", "触发 Tier 2 强提醒审批"),
        rel("ZR61", "P_JIANG", "P_SUN", "协作", "接入日历空闲时段支撑 Tier 1 回复", "工作与职业", "z22", "原生定时任务"),
        rel("ZR62", "P_TANG", "P_WEI", "协作", "Notion 工作区 Phase 0 导入测试", "工作与职业", "z19", "只读 Markdown 目录"),
        rel("ZR63", "P_PENG", "P_CHEN", "协作", "对齐 OpenClaw 安全钩子与 Tier 3 硬拦截", "工作与职业", "z23", "读取 action-policy.md"),

        # 顾问学术簇
        rel("ZR64", "P_CHEN", "P_GU", "顾问", "按域物理隔离威胁模型评审", "工作与职业", "z15", "物理分目录隔离"),
        rel("ZR65", "P_SUXIN", "P_ZHENG", "顾问", "渐进自治与可审查图谱交互体验研究", "工作与职业", "z17", "4 层渐进置信门禁"),
        rel("ZR66", "P_LU", "P_WU", "顾问", "只追加证据与时间窗知识图谱建模", "工作与职业", "z18", "保留原始消息证据与时间窗"),
        rel("ZR67", "P_WANG", "P_YAO", "顾问", "实时采样本人发言与风格一致性指标", "工作与职业", "z20", "语气和本人几乎一致"),
        rel("ZR68", "P_GU", "P_WU", "学术", "合写可审计个人记忆架构评述", "工作与职业", "z18", "避免画像在长期更新中静默漂移"),

        # 开源社区簇（含二度节点）
        rel("ZR69", "P_YE", "P_GAO", "社区", "共同评审跨 Agent Skill 规范", "工作与职业", "z25", "一键粘贴自适配安装 prompt"),
        rel("ZR70", "P_YE", "P_YAN", "社区", "共创 Phase 0 笔记库与纪要接入配方", "工作与职业", "z26", "Obsidian 笔记库和会议纪要"),
        rel("ZR71", "P_ZHU", "P_LIANG", "协作", "中文字体渲染与零换行布局走查", "工作与职业", "z02", "左图 46% 右详情 54%"),
        rel("ZR72", "P_YE", "P_TIAN", "社区", "万级语料本地索引性能评测", "工作与职业", "z24", "Agent-as-Adapter Phase 0"),
        rel("ZR73", "P_GAO", "P_MO", "社区", "打磨移动端 Tier 2 审批卡片摘要", "工作与职业", "z25", "Claude Code 和 Codex"),
        rel("ZR74", "P_LINN", "P_SHENY", "社区", "暖灰编辑感配色与缩放快捷键讨论", "工作与职业", "z31", "胶囊标签"),
        rel("ZR75", "P_GU", "P_FAN", "社区", "纯断网静态离线 HTML 隐私核验", "工作与职业", "z15", "物理分目录隔离"),
        rel("ZR76", "P_ZHANG", "P_REN", "朋友", "对比 Markdown Persona Pack 与 RAG 记忆", "工作与职业", "z33", "比黑盒向量库直观太多了"),
        rel("ZR77", "P_SHEN", "P_CAI", "朋友", "交流非商用开源协议与商业化边界", "工作与职业", "z16", "PolyForm Noncommercial 1.0.0"),

        # --- 带证据的事实 ---
        # 核心本人事实 (8 条)
        fact("ZF01", "P_LINMO", "工程原则", "核心脚本严格保持 Python 3.10+ 标准库零依赖，不引入重型三方框架", "工作与职业", "architecture", "2026-12-03", "z04", "稳，坚持零依赖，千万别引入重框架。"),
        fact("ZF02", "P_LINMO", "隐私隔离架构", "每个授权域（work/public/full）编译为独立物理目录，不依赖单靠 prompt 约束", "项目与活动", "security", "2026-12-14", "z15", "工作画像和私人画像一定要物理分目录隔离，千万别只靠 prompt 叮嘱。"),
        fact("ZF03", "P_LINMO", "开源协议选型", "采用 PolyForm Noncommercial 1.0.0：个人与研究免费，商用需事先获取授权", "工作与职业", "licensing", "2026-12-15", "z16", "直接用 PolyForm Noncommercial 1.0.0 最规范。"),
        fact("ZF04", "P_LINMO", "图谱交互偏好", "敲定左图 46% + 右详情 54% 自适应双栏、增量高亮单按钮与二次点击取消选中", "项目与活动", "graph-ui", "2026-12-01", "z02", "左图 46% 右详情 54% 刚好。把增量高亮单按钮和二次点击取消选中保留好就行。"),
        fact("ZF05", "P_LINMO", "零耦合生态策略", "通过 3 个正交 Skill 与一键粘贴引导，让任意 Personal Agent 零耦合接入", "项目与活动", "architecture", "2026-12-11", "z12", "这样任何 personal agent 都能自己下载配好，不用耦合内部目录。"),
        fact("ZF06", "P_LINMO", "发布门禁要求", "要求 release_check.py 对本地路径、私人邮箱和密钥全部 fail-closed 拦截", "项目与活动", "security", "2026-12-05", "z06", "release_check.py 也要对任何本地路径、私人邮箱和密钥 fail-closed。"),
        fact("ZF07", "P_LINMO", "首屏展示要求", "发布前将中英文高密度图谱截图嵌入 README 并确保门禁零告警", "项目与活动", "launch", "2026-12-12", "z14", "把截图嵌进 README，release_check 零告警就可以发。"),
        fact("ZF08", "P_LINMO", "元旦返乡行程", "已预订 12 月 30 日晚间返乡航班回家吃元旦团圆饭", "生活与个人", "personal", "2026-12-19", "z28", "买好了，30 号晚上到家。"),

        # 研发与设计事实
        fact("ZF09", "P_SUXIN", "图谱视觉体系", "主导力导向节点丰富度缩放、暖灰编辑感底色与双栏自适应卡片层级", "项目与活动", "graph-ui", "2026-12-01", "z01", "力导向图谱的节点丰富度缩放和双栏卡片间距我改完一版了"),
        fact("ZF10", "P_ZHOU", "零依赖流水线", "维护纯 Python 3.10+ 标准库编译脚本，Windows/macOS 64 项单测 0.4s 全绿", "工作与职业", "architecture", "2026-12-03", "z03", "纯 Python 3.10 标准库零依赖脚本在 Windows 和 macOS 上 64 个单测全绿"),
        fact("ZF11", "P_CHEN", "Tier 3 硬拦截", "锁死密码管理器、支付结账页、系统提权框与破坏性删除命令的无条件拦截", "项目与活动", "security", "2026-12-05", "z05", "Tier 3 硬拦截规则已经锁死"),
        fact("ZF12", "P_LU", "编译性能优化", "将 250+ 节点图谱的域裁剪与 Persona Pack 编译耗时压缩至 120ms 以内", "项目与活动", "architecture", "2026-12-06", "z07", "250+ 节点图谱的域裁剪和 Persona Pack 编译压到了 120ms 以内。"),
        fact("ZF13", "P_XIE", "防遮挡物理算法", "调优径向斥力与 AABB 标签防遮挡算法，确保 50+ 节点高密度圈层清晰可读", "项目与活动", "graph-ui", "2026-12-07", "z08", "调优了径向斥力和 AABB 标签防遮挡算法，50 人多圈层密集群集也不糊字。"),
        fact("ZF14", "P_WEN", "三份核心规范", "定稿 corpus-v1、persona-pack-v1 与 action-policy-v1 规范文档", "项目与活动", "docs", "2026-12-08", "z09", "corpus-v1、persona-pack-v1 和 action-policy-v1 三份规范文档都定稿了。"),
        fact("ZF15", "P_HAN", "增量回归测试", "补齐夜间 Delta 增量合并与旧事实归档的自动化回归测试集", "项目与活动", "architecture", "2026-12-09", "z10", "补齐了夜间 Delta 增量合并与旧事实归档的回归测试集。"),
        fact("ZF16", "P_WANG", "v0.2 评测基线", "准备基于多圈层合成语料的留出评测集，用于验证风格还原度与增量合并", "项目与活动", "evals", "2026-12-09", "z10", "回归测试集"),
        fact("ZF17", "P_ZHU", "弹窗阅读卡", "实现紧凑标题行、点击弹窗阅读证据卡与中英文瞬时无刷新切换", "项目与活动", "graph-ui", "2026-12-01", "z02", "左图 46% 右详情 54%"),
        fact("ZF18", "P_MA", "一步渲染体验", "将 render_graph_view.py 的 --corpus 设为可选，支持单命令从 knowledge.json 出图", "项目与活动", "architecture", "2026-12-03", "z03", "零依赖脚本"),

        # 产品管理与生态事实
        fact("ZF19", "P_SHEN", "三正交 Skill 架构", "主导拆分 mirrorborn-profile / update / act 三个正交 Skill，适配任意 Personal Agent", "工作与职业", "architecture", "2026-12-11", "z11", "开源版本拆成 3 个正交 skill"),
        fact("ZF20", "P_LINY", "发布验收清单", "统筹中英文高密度示例集、一键粘贴引导与 v1.0 发布验收", "项目与活动", "launch", "2026-12-12", "z13", "中英文两套高密度合成图谱、3 个 skill、外加一键安装引导"),
        fact("ZF21", "P_QIN", "商用授权对接", "统一处理 PolyForm Noncommercial 1.0.0 下的企业商用授权问询", "工作与职业", "licensing", "2026-12-15", "z16", "个人免费但商用需授权"),
        fact("ZF22", "P_TANG", "Today AI 零代码挂载", "Today AI 已验证直接挂载 persona-pack/work/ 只读 Markdown 目录", "项目与活动", "ecosystem", "2026-12-17", "z19", "Today AI 已经可以直接挂载 persona-pack/work/ 只读 Markdown 目录了。"),
        fact("ZF23", "P_DU", "Muse 兼容验证", "Muse Agent 首次挂载 CORE.md 与 people/*.md 人物卡一次跑通", "项目与活动", "ecosystem", "2026-12-18", "z21", "Muse Agent 首次挂载 CORE.md 和 people/*.md 一次跑通。"),
        fact("ZF24", "P_JIANG", "Distinct 定时同步", "将每晚 mirrorborn-update 接入 Distinct 原生定时任务调度器", "项目与活动", "ecosystem", "2026-12-18", "z22", "Distinct 个人助理已经把每晚 mirrorborn-update 接进原生定时任务了。"),
        fact("ZF25", "P_PENG", "OpenClaw 安全桥", "OpenClaw 网关直接解析 action-policy.md 触发 Tier 2 强提醒确认", "项目与活动", "security", "2026-12-18", "z23", "OpenClaw 网关直接读取 action-policy.md 来触发 Tier 2 强提醒审批。"),
        fact("ZF26", "P_XU", "IM 起草实测", "在飞书与 Telegram 实测 mirrorborn-act Tier 0 起草模式，语气自然贴近本人", "项目与活动", "ecosystem", "2026-12-17", "z20", "在飞书和 Telegram 测了 mirrorborn-act 的 Tier 0 起草模式"),

        # 顾问与社区事实
        fact("ZF27", "P_GU", "物理隔离建议", "强调工作域与私人域编译至完全独立物理目录，杜绝上下文串扰", "项目与活动", "security", "2026-12-14", "z15", "工作画像和私人画像一定要物理分目录隔离"),
        fact("ZF28", "P_HE", "协议定稿建议", "建议采用 PolyForm Noncommercial 1.0.0 兼顾个人免费与商用授权保留", "工作与职业", "licensing", "2026-12-15", "z16", "直接用 PolyForm Noncommercial 1.0.0 最规范。"),
        fact("ZF29", "P_ZHENG", "渐进自治研究", "验证 4 层置信门禁可大幅降低用户对行动型数字分身的控制焦虑", "项目与活动", "security", "2026-12-15", "z17", "4 层渐进置信门禁能显著提升用户对数字分身的信任。"),
        fact("ZF30", "P_WU", "证据溯源建议", "建议所有事实保留原始消息证据与时间窗，避免长期更新静默漂移", "项目与活动", "architecture", "2026-12-16", "z18", "所有事实保留原始消息证据与时间窗"),
        fact("ZF31", "P_YE", "Phase 0 评审认可", "高度认可 Agent-as-Adapter Phase 0 动态适配任意导出数据，摆脱平台绑定", "项目与活动", "ecosystem", "2026-12-19", "z24", "Agent-as-Adapter Phase 0 思路很赞"),
        fact("ZF32", "P_GAO", "一键安装实测", "在 Claude Code 与 Codex 中一次跑通 README 顶部的一键粘贴自适配 Prompt", "项目与活动", "launch", "2026-12-19", "z25", "在 Claude Code 和 Codex 里实测了一键粘贴自适配安装 prompt，一次成功。"),
        fact("ZF33", "P_YAN", "Obsidian 接入配方", "补充了 Obsidian 双链笔记与会议纪要接入 Phase 0 的实践模板", "项目与活动", "ecosystem", "2026-12-19", "z26", "补充了 Obsidian 笔记库和会议纪要接入 Phase 0 的实践模板。"),

        # --- 夜间 Delta D20261221（+6 新节点，+6 更新节点，18 条新增关系/事实）---
        rel("ZD01", "P_LINMO", "P_BAI", "同事", "开发者关系，负责 60 秒开源展示视频", "工作与职业", "z29", "协助制作 60 秒交互图谱与 Persona Pack 开源展示视频", added_in="D20261221"),
        rel("ZD02", "P_BAI", "P_SUXIN", "协作", "配合打磨展示视频与 README 高分截图", "工作与职业", "z31", "高分 README 预览图都导出了", added_in="D20261221"),
        rel("ZD03", "P_LINMO", "P_FANG", "合作", "本地模型硬件基准测试伙伴", "工作与职业", "z32", "本地 5090 跑 Ollama + Mirrorborn Persona Pack", added_in="D20261221"),
        rel("ZD04", "P_FANG", "P_LU", "协作", "压测本地上下文窗口与编译包体积", "工作与职业", "z32", "首字延迟很低，纯离线可用", added_in="D20261221"),
        rel("ZD05", "P_LINMO", "P_SONG", "朋友", "前同事，中文 50 人图谱体验评审", "工作与职业", "z33", "看到新的 50 人中文多圈层图谱", added_in="D20261221"),
        rel("ZD06", "P_LINMO", "P_QIAO", "合作", "v1.1 macOS 语音+桌面 Agent 联动伙伴", "工作与职业", "z34", "macOS 语音+桌面端 Agent 联动原型", added_in="D20261221"),
        rel("ZD07", "P_QIAO", "P_ZHENG", "顾问", "桌面端人工优先接管与悬浮引导交互", "工作与职业", "z34", "macOS 语音+桌面端 Agent 联动原型", added_in="D20261221"),
        rel("ZD08", "P_YE", "P_CHENG", "社区", "GitHub Pages 在线图谱自动发布模板", "工作与职业", "z35", "GitHub Pages 一键发布在线交互图谱", added_in="D20261221"),
        rel("ZD09", "P_GU", "P_SHI", "学术", "共推物理按域隔离隐私架构范式", "工作与职业", "z36", "按域物理分目录隔离是个人 Agent 隐私落地的实用范式", added_in="D20261221"),
        fact("ZD10", "P_BAI", "展示视频脚本", "重点演示 50+ 节点多圈层力导向图谱、点击展开证据卡与夜间 Delta 高亮视图", "项目与活动", "launch", "2026-12-21", "z30", "重点展示多圈层力导向图谱、点击展开证据卡和夜间 Delta 高亮视图。", added_in="D20261221"),
        fact("ZD11", "P_SUXIN", "胶囊徽章定稿", "导出翡翠绿（新增）与琥珀黄（更新）胶囊标签及高分 README 预览图", "项目与活动", "graph-ui", "2026-12-21", "z31", "新版翡翠绿（新增）与琥珀黄（更新）胶囊标签和高分 README 预览图都导出了。", added_in="D20261221"),
        fact("ZD12", "P_FANG", "本地离线实测", "在 RTX 5090 上验证 Ollama + Mirrorborn Persona Pack 纯离线低延迟运行", "项目与活动", "ecosystem", "2026-12-21", "z32", "本地 5090 跑 Ollama + Mirrorborn Persona Pack 首字延迟很低，纯离线可用。", added_in="D20261221"),
        fact("ZD13", "P_SONG", "高密度图谱反馈", "认可 50 人中文多圈层图谱与二次点击取消选中交互，显著优于黑盒向量记忆库", "兴趣与话题偏好", "graph-ui", "2026-12-21", "z33", "比黑盒向量库直观太多了。", added_in="D20261221"),
        fact("ZD14", "P_QIAO", "v1.1 桌面端原型", "规划 Mirrorborn v1.1 的 macOS 语音+桌面 Agent 与 action-policy.md 联动原型", "项目与活动", "ecosystem", "2026-12-21", "z34", "正在规划 Mirrorborn v1.1 的 macOS 语音+桌面端 Agent 联动原型。", added_in="D20261221"),
        fact("ZD15", "P_CHENG", "Pages 发布模板", "提交 GitHub Actions 模板实现在线交互 HTML 图谱一键部署到 GitHub Pages", "项目与活动", "launch", "2026-12-21", "z35", "提了一个 GitHub Pages 一键发布在线交互图谱的 Actions 模板。", added_in="D20261221"),
        fact("ZD16", "P_SHI", "隐私范式评述", "撰文认可按授权域物理分目录隔离是个人 Agent 隐私落地的实用范式", "项目与活动", "security", "2026-12-21", "z36", "认可按域物理分目录隔离是个人 Agent 隐私落地的实用范式。", added_in="D20261221"),
        fact("ZD17", "P_ZHOU", "Windows 编码兜底", "补齐 compile_persona_pack.py 与中文示例脚本在 Windows 控制台的 UTF-8 兼容", "项目与活动", "architecture", "2026-12-21", "z03", "Windows 和 macOS 上 64 个单测全绿", added_in="D20261221"),
        fact("ZD18", "P_LINY", "v1.0 发布放行", "确认中英文高密度图谱、3 个 Skill 与零失败隐私门禁均达 v1.0 发布标准", "项目与活动", "launch", "2026-12-21", "z14", "release_check 零告警就可以发", added_in="D20261221"),
    ]

    knowledge_full = {
        "owner": "P_LINMO",
        "people": people_list,
        "claims": claims,
        "dyads": [
            {"person": "P_SUXIN", "closeness": "close", "registers": ["直接", "高频协作"], "summary": "设计评审直奔重点，给明确视觉与交互约束。", "warmth": {"level": 4, "label": "热情", "reason": "肯定成果并快速收敛方案。", "evidence": [{"message_id": "z02", "quote": "清爽多了，左图 46% 右详情 54% 刚好。"}]}, "evidence": [{"message_id": "z02", "quote": "清爽多了，左图 46% 右详情 54% 刚好。"}]},
            {"person": "P_ZHOU", "closeness": "close", "registers": ["简短", "工程向"], "summary": "高信任度技术同步，言简意赅，坚持零依赖。", "warmth": {"level": 4, "label": "热情", "reason": "干脆利落，彼此默契。", "evidence": [{"message_id": "z04", "quote": "稳，坚持零依赖，千万别引入重框架。"}]}, "evidence": [{"message_id": "z04", "quote": "稳，坚持零依赖，千万别引入重框架。"}]},
            {"person": "P_SHEN", "closeness": "close", "registers": ["战略", "高效"], "summary": "联合创始人之间围绕 3 正交 Skill 与生态定位快速对齐。", "warmth": {"level": 4, "label": "热情", "reason": "产品直觉高度一致。", "evidence": [{"message_id": "z12", "quote": "对，这样任何 personal agent 都能自己下载配好"}]}, "evidence": [{"message_id": "z12", "quote": "对，这样任何 personal agent 都能自己下载配好"}]},
            {"person": "P_GU", "closeness": "close", "registers": ["严谨", "隐私优先"], "summary": "安全架构讨论强调物理隔离而非软约束。", "warmth": {"level": 3, "label": "稳健", "reason": "原则性强，直击本质。", "evidence": [{"message_id": "z15", "quote": "工作画像和私人画像一定要物理分目录隔离"}]}, "evidence": [{"message_id": "z15", "quote": "工作画像和私人画像一定要物理分目录隔离"}]},
            {"person": "P_TANG", "closeness": "close", "registers": ["合作", "开放"], "summary": "Today AI 生态对接顺畅，零改造跑通目录挂载。", "warmth": {"level": 4, "label": "热情", "reason": "反馈积极迅速。", "evidence": [{"message_id": "z19", "quote": "Today AI 已经可以直接挂载 persona-pack/work/ 只读 Markdown 目录了。"}]}, "evidence": [{"message_id": "z19", "quote": "Today AI 已经可以直接挂载 persona-pack/work/ 只读 Markdown 目录了。"}]},
            {"person": "P_LINXI", "closeness": "inner", "registers": ["轻松", "家人"], "summary": "家人日常闲聊与节假日返乡安排（工作域已物理隔离）。", "warmth": {"level": 5, "label": "亲密", "reason": "亲妹妹。", "evidence": [{"message_id": "z28", "quote": "买好了，30 号晚上到家。"}]}, "evidence": [{"message_id": "z28", "quote": "买好了，30 号晚上到家。"}]},
        ],
        "rules": [
            {"id": "ZRL01", "title": "一两句话直奔结论，拒绝客套废话", "principle": "日常工作回复控制在 1–2 句，先给肯定或明确约束，不写 AI 式套话。", "profile_layer": "common", "applies_to": "all", "subclaims": [{"text": "给出明确设计或架构边界（例如零依赖、46/54 布局比例）。"}]},
            {"id": "ZRL02", "title": "安全与隐私边界优先结构性物理隔离", "principle": "工作域与私人域必须物理分目录编译，高风险操作统一交由 Tier 3 硬拦截。", "profile_layer": "common", "applies_to": "work", "subclaims": [{"text": "所有外部承诺、排期拍板与商用报价均属于 Tier 2，需先起草并强提醒本人确认。"}]},
            {"id": "ZRL03", "title": "坚持 Python 标准库零依赖", "principle": "核心编译与渲染脚本不引入重型三方包，确保在任意 Agent 环境开箱即用。", "profile_layer": "common", "applies_to": "work", "subclaims": [{"text": "仅使用 Python 3.10+ 标准库。"}]},
            {"id": "ZRL04", "title": "区分诊断性推断与本人先例拍板", "principle": "域内事实排查类推断在明确标注不确定性后可走 Tier 1；任何缺少 Persona Pack 明确先例的观点、方案推荐、取舍或个人决策均降级至 Tier 2 等待本人拍板。", "profile_layer": "common", "applies_to": "all", "subclaims": [{"text": "起草回复前先采样当前对话中最近 5–8 条本人历史发言对齐语气。"}]},
        ],
        "queue": [],
    }
    write_json(HERE / "knowledge-full.json", knowledge_full)
    write_json(HERE / "scope-work.json", {
        "note": "工作域：物理裁剪私人家庭与生活圈节点（林溪、林母、刘洋、周敏）及个人返乡行程。",
        "drop_people": ["P_LINXI", "P_MOM", "P_LIU", "P_ZHOU2"],
        "drop_claims": ["ZF08"],
    })
    write_json(HERE / "delta-report.json", {
        "version": "D20261221",
        "new_people": [
            {"id": "P_BAI", "name": "白露"},
            {"id": "P_FANG", "name": "方舟"},
            {"id": "P_SONG", "name": "宋知"},
            {"id": "P_QIAO", "name": "乔安"},
            {"id": "P_CHENG", "name": "程昱"},
            {"id": "P_SHI", "name": "施博士"},
        ],
        "new_claims": [f"ZD{i:02d}" for i in range(1, 19)],
    })

    subprocess.run([
        sys.executable, str(PROFILE_SCRIPTS / "apply_scope.py"),
        "--knowledge", str(HERE / "knowledge-full.json"),
        "--scope", str(HERE / "scope-work.json"),
        "--out", str(HERE / "knowledge-work.json"),
    ], check=True)
    subprocess.run([
        sys.executable, str(PROFILE_SCRIPTS / "render_graph_view.py"),
        "--knowledge", str(HERE / "knowledge-work.json"),
        "--corpus", str(corpus_dir),
        "--out", str(HERE / "view-work.html"),
    ], check=True)
    subprocess.run([
        sys.executable, str(UPDATE_SCRIPTS / "render_delta_graph_view.py"),
        "--knowledge", str(HERE / "knowledge-work.json"),
        "--corpus", str(corpus_dir),
        "--delta-report", str(HERE / "delta-report.json"),
        "--out", str(HERE / "delta-view-work.html"),
    ], check=True)
    subprocess.run([
        sys.executable, str(PROFILE_SCRIPTS / "compile_persona_pack.py"),
        "--knowledge", str(HERE / "knowledge-work.json"),
        "--scope", "work",
        "--out", str(HERE / "persona-pack" / "work"),
    ], check=True)
    print("Rich Chinese synthetic example (Lin Mo, 50+ nodes) generated and verified successfully.")


if __name__ == "__main__":
    main()
