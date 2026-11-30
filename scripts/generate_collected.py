#!/usr/bin/env python3
"""Build case files and INDEX.md from extracted ChatGPT share JSON."""

from __future__ import annotations

import json
import re
from pathlib import Path

JSON_DIR = Path("/tmp/chatgpt-legacy-json")
OUT_DIR = Path("/workspace/ChatGPT-Legacy/examples/collected")
EXAMPLES_DIR = Path("/workspace/ChatGPT-Legacy/examples")
ROOT = Path("/workspace/ChatGPT-Legacy")

LONG_CHAR_THRESHOLD = 20000

# Messages that are tool plumbing, not style exemplars
BASH_HINTS = (
    "bash -lc",
    "CODEX_PRIMARY_RUNTIME",
    "rg --files",
    "/home/oai/skills/",
    "sed -n '",
)


CASES: list[dict] = [
    {
        "id": "6b0cc9ac-7334-83ea-a0ce-19b2aaeb244d",
        "title_override": None,
        "topic": "导读 Piloto 等 2022 年论文：PLATO 与直觉物理学习",
        "primary": "科学知识",
        "secondary": ["图片类回答", "复杂综合"],
        "tags": ["认知科学", "人工智能", "发展心理学", "论文导读"],
        "style": "分阶段、研究问题驱动的论文导读；先建知识框架再进入实验与模型；使用标题层级和表格。分享页中工具输出被遮挡，用户另外保存了概念对比图、大数字指标卡、条形图和并列流程卡，代表希望保留的图文混排方式。",
        "screenshots": [
            ("assets/6b0cc9ac-object-centric-vs-flat.png", "Object-centric vs Flat 对比示意图（PLATO vs Flat Model）"),
            ("assets/6b0cc9ac-four-metric-cards.png", "四宫格数据卡：300,000 / 50,000 / 约 28 小时 / 75%"),
            ("assets/6b0cc9ac-bar-chart-generalization.png", "横向条形图「跨数据集泛化准确率」（Fig. 7，虚线 50%）"),
            ("assets/6b0cc9ac-parallel-process-cards.png", "并列流程卡：场景中心表征 vs 物体中心表征"),
        ],
        "need_screenshot": "已有用户截图",
    },
    {
        "id": "6b0cca8e-29d4-83ea-addf-7d668794b21d",
        "topic": "比较 VCSEL、PCSEL、TCSEL 的原理、制程与产业化阶段",
        "primary": "科学知识",
        "secondary": ["技术问题", "图片类回答"],
        "tags": ["光学", "半导体激光器", "产业化"],
        "style": "高信息密度的技术对比：先抓住三者真正的本质差别，再分技术讲原理、方法、优劣和产业阶段，并区分已知事实与对量产时间的审慎判断。分享页含 DIL 生成式界面与 AsyncImage，正文是 fallback Markdown，渲染后的对比图未见。",
        "need_screenshot": "建议补截图（概念对比/产业阶段图）",
    },
    {
        "id": "6b0ccaae-2fb8-83ea-ba5e-919c26f7c648",
        "topic": "导读世界模型与 Physical AI 综述（含不确定性与控制）",
        "primary": "科学知识",
        "secondary": [],
        "tags": ["人工智能", "世界模型", "Physical AI", "机器人", "论文导读"],
        "style": "先定性这是综述而非新架构论文，再给出阅读路线和核心思想，随后按阶段进入数学基础。有 DIL 界面，无 AsyncImage 标记。",
        "need_screenshot": "建议视情况补截图（若原回答含框架图）",
    },
    {
        "id": "6b0ccab8-ffa8-83ea-8595-725d5a834df3",
        "topic": "导读 Physical AI 综述：对齐感知、推理、建模与交互",
        "primary": "科学知识",
        "secondary": [],
        "tags": ["人工智能", "Physical AI", "具身智能", "论文导读"],
        "style": "以论文基本信息表开篇，用简单场景解释四种能力，再按引言与理论基础精读。含 DIL 与 AsyncImage，渲染图未见。",
        "need_screenshot": "建议补截图",
    },
    {
        "id": "6b0ccac2-4140-83ea-a612-8a72ebd61fe6",
        "topic": "导读物理信息计算机视觉（PICV）综述",
        "primary": "科学知识",
        "secondary": [],
        "tags": ["计算机视觉", "计算成像", "物理信息机器学习", "论文导读"],
        "style": "明确建议不要逐段翻译，先建立领域知识框架，再讲三种物理信息融入策略。含 DIL 与 AsyncImage。",
        "need_screenshot": "建议补截图",
    },
    {
        "id": "6b0ccacf-ebc4-83ea-b928-fa8cb6427b8c",
        "topic": "长程导读广角超透镜文献，并对照用户指出的图做读图",
        "primary": "科学知识",
        "secondary": ["图片类回答"],
        "tags": ["光学", "超透镜", "纳米光子学", "论文导读", "读图"],
        "style": "多轮、逐步推进的精读；后半段直接在用户提供的图上解释如何读相位与角度关系，并用公式和可视化标记辅助。分享页中有大量工具输出被遮，以及 visualize 标记，交互图本身不可见。",
        "need_screenshot": "建议补截图（读图标注、交互可视化）",
    },
    {
        "id": "6b0ccae2-1a40-83e9-a6db-27e18f7d5f7d",
        "topic": "升华大学叙事主旨，并改写成小红书文案",
        "primary": "日常交流",
        "secondary": ["图片类回答"],
        "tags": ["内容创作", "大学生活叙述", "小红书文案"],
        "style": "先回应用户自己提出的主旨调整，再落到可发表的文案。用户附图在分享页中只剩资源指针，图本身不可见。",
        "need_screenshot": "如需保留附图版式，请另存用户原图",
    },
    {
        "id": "6b0ccaef-da8c-83ea-94e9-7e0de3a93a0b",
        "topic": "导读 DINO 论文：自监督视觉 Transformer 中涌现的性质",
        "primary": "科学知识",
        "secondary": [],
        "tags": ["计算机视觉", "自监督学习", "Transformer", "论文导读"],
        "style": "先抓住主线和研究价值，并标明所依据的 arXiv 版本与页码。文中有引用/生成式界面标记；部分工具输出被遮。",
        "need_screenshot": "建议视情况补截图",
    },
    {
        "id": "6b0ccafe-6fe0-83ea-acc0-7f4c666aece0",
        "topic": "策划小红书 AI 应用选题，并深入到 AI 做问卷",
        "primary": "日常交流",
        "secondary": ["技术问题"],
        "tags": ["内容运营", "AI 应用教学", "小红书"],
        "style": "根据用户纠正（面向中年用户、问卷逻辑跳转）收窄选题，再展开可执行的内容方案。有工具输出被遮，可视化是否存在无法从正文确认。",
        "need_screenshot": "若原回答含选题卡片或流程图，建议补截图",
    },
    {
        "id": "6b0ccb12-0cc8-83ea-a8fc-2d2a00dbe9f2",
        "topic": "解释传统光学扩大视场为何变难，并改写成博客表述",
        "primary": "科学知识",
        "secondary": ["日常交流"],
        "tags": ["光学", "成像系统", "像差", "科普写作"],
        "style": "把一段压缩的专业表述拆成主线：对称性、斜入射、Luneburg/复眼与球面传感器难题，再讨论如何写成 blog。有工具输出被遮。",
        "need_screenshot": "若原回答含示意图，建议补截图",
    },
    {
        "id": "6b0ccb1c-6ef0-83e9-9dfc-da36425394ef",
        "topic": "润色「科研创新服务国家需求」的思政论述",
        "primary": "历史政治",
        "secondary": ["日常交流"],
        "tags": ["思政写作", "科研与国家需求", "公文润色"],
        "style": "按用户追加的要求（具体举措、身份视角、与党的领导的衔接）改写论述，结构清楚，但不属于多视角历史分析。分享页以写作块形式导出。",
        "need_screenshot": "不必优先补截图",
    },
    {
        "id": "6b0ccb2c-bd48-83e8-8e1d-39ae450c266a",
        "topic": "解释 Codex 如何复现超透镜 Doublet 仿真及当前结果",
        "primary": "技术问题",
        "secondary": ["科学知识", "图片类回答"],
        "tags": ["计算成像", "超透镜", "科研工程", "光学仿真"],
        "style": "把工程任务翻译成「在做什么、系统是什么、算了哪几步、对比了什么、得到什么」。正文出现大字号指标（如 80.3%），属于用户喜欢的指标卡风格；DIL 渲染结果未见。",
        "need_screenshot": "建议补截图（指标卡/焦斑对比）",
    },
    {
        "id": "6b0ccb38-49c4-83ea-a763-889cd62f09a6",
        "topic": "策划「AI 做 PPT」小红书图文教程的页序与画面",
        "primary": "日常交流",
        "secondary": ["图片类回答", "技术问题"],
        "tags": ["内容运营", "教程策划", "小红书", "AI 应用"],
        "style": "多轮迭代教程结构，并响应用户对「AI 味过重」、手稿布局和真实案例的反馈。这是图文教程的策划样本，页面效果本身在分享页中不可见。",
        "need_screenshot": "建议补截图（教程页/HTML）",
    },
    {
        "id": "6b0ccb46-4088-83e9-98a2-1328086d6a87",
        "topic": "策划大学四年成长故事视频的主线、分镜与 HTML 片段",
        "primary": "日常交流",
        "secondary": ["复杂综合", "图片类回答"],
        "tags": ["内容创作", "分镜设计", "大学生活叙述"],
        "style": "从主题句推进到分镜和时间轴，再按用户指定段落输出可保存的 HTML。含 DIL 与 AsyncImage。",
        "need_screenshot": "建议补截图（分镜或 HTML 页）",
    },
    {
        "id": "6b0ccb50-dae8-83e9-b505-917d19743eac",
        "topic": "为手绘风格本科生活故事找主题、主线与节奏",
        "primary": "日常交流",
        "secondary": ["复杂综合"],
        "tags": ["内容创作", "个人叙事", "大学生活叙述"],
        "style": "长程共同改写个人叙事：把逐年经历收束成可拍摄的主题，并随用户补充不断调整大一至大四的重点。含 DIL 与 AsyncImage。",
        "need_screenshot": "若有手绘分镜或结构图，建议补截图",
    },
    {
        "id": "6b0ccb5b-46d4-83ea-a1cd-48c825e389a2",
        "topic": "概括 CNN 与 ViT 的假设差异，并解释 BERT",
        "primary": "科学知识",
        "secondary": ["技术问题", "图片类回答"],
        "tags": ["深度学习", "计算机视觉", "自然语言处理"],
        "style": "直接回应用户关于归纳偏置的判断，再做概念对比；后续简短解释 BERT。这类对比很适合用户偏好的概念对比图，分享页有 AsyncImage，但图未见。",
        "need_screenshot": "建议补截图（概念对比图）",
    },
    {
        "id": "6b0ccb68-28d4-83ea-9b2d-c9974618e7a3",
        "topic": "分阶段导读 Sitzmann 等端到端光学与图像处理优化论文，并讨论 Zernike 参数化",
        "primary": "科学知识",
        "secondary": ["图片类回答"],
        "tags": ["计算成像", "衍射光学", "图像重建", "论文导读"],
        "style": "先讲清核心思想（光学不必先成像清晰，只要信息可被算法恢复），再按公式讲物理意义，并对照论文图。对 Zernike 是否优于高度图给出有保留的判断，而不是替论文夸大结论。文中引用的论文图路径在分享页无法打开。",
        "need_screenshot": "建议补截图（论文图讲解、对比卡）",
    },
    {
        "id": "6b0ccb7c-c300-83ea-8945-5889c41a6893",
        "topic": "为《Attention Is All You Need》制定分步提纲，并做精读、博客与面试追问",
        "primary": "科学知识",
        "secondary": ["技术问题"],
        "tags": ["深度学习", "Transformer", "自然语言处理", "论文导读"],
        "style": "先给理解顺序，再按用户指定的步骤展开 Encoder/Decoder；随后转到博客结构与较刁钻的面试追问。含 DIL 与 AsyncImage。",
        "need_screenshot": "建议补截图（结构图/步骤卡）",
    },
    {
        "id": "6b0ccb88-32e4-83e9-a432-dc85c6940a30",
        "title_override": "大学成长反思",
        "title_note": "分享页自带标题字段为损坏字符串「大学成长反思\")]」，此处按可读标题记录。",
        "topic": "润色大学各阶段叙事文案，并总结写作风格",
        "primary": "日常交流",
        "secondary": [],
        "tags": ["内容创作", "个人叙事", "文案润色"],
        "style": "多轮润色个人文本，并能应要求总结自己的写作风格。适合作为日常语言与叙事节奏的样本。",
        "need_screenshot": "不必优先补截图",
    },
    {
        "id": "6b0ccb92-77e8-83ea-b587-a036b8eb4ff3",
        "topic": "设计一款 iPhone 专注计时应用的信息架构与界面",
        "primary": "技术问题",
        "secondary": ["图片类回答"],
        "tags": ["产品设计", "UI", "移动应用"],
        "style": "先补全使用流程和界面分工，再说明视觉方向。但生成界面视觉稿的工具输出在分享页中被遮挡，目前几乎只剩下文字计划，风格样本不完整。",
        "need_screenshot": "急需补截图（各界面视觉稿）",
    },
    {
        "id": "6b0ccb9d-3784-83e9-aa36-9f20d345a5f8",
        "topic": "检索并梳理广角超透镜代表性文献",
        "primary": "科学知识",
        "secondary": [],
        "tags": ["光学", "超透镜", "文献调研"],
        "style": "先限定检索口径和截止日期，再用表格比较视场、验证方式与限制，并区分 FOV 与 NA。检索工具输出被遮，结论表保留在正文中。",
        "need_screenshot": "不必优先补截图（正文已有对比表）",
    },
    {
        "id": "6b0ccba6-4650-83e9-8a4a-481fb0fd3b19",
        "topic": "解释什么是「有高级感」的 UI 设计",
        "primary": "技术问题",
        "secondary": ["图片类回答"],
        "tags": ["UI 设计", "视觉设计"],
        "style": "把含糊的「高级感」拆成可观察的部分，并区分精致外观与成熟使用。助手提到可切换的可视化示例和 HTML，但这些在分享页中被遮或无法打开。",
        "need_screenshot": "急需补截图（对比示例/交互页）",
    },
    {
        "id": "6b0cc65e-e120-83e9-b6c6-cb88a9f76a06",
        "topic": "改写并策划海外社会实践经验的小红书图文",
        "primary": "日常交流",
        "secondary": ["图片类回答"],
        "tags": ["内容运营", "社会实践", "小红书"],
        "style": "先指出结构问题，再给出海外篇的差异化定位和逐页策划，并落到标题与正文。这是内容结构样本；版式效果需截图才能保留。",
        "need_screenshot": "建议补截图（图文页版式）",
    },
    {
        "id": "6b0ccbc1-5984-83ea-a5a1-57f5e5f35ce1",
        "topic": "判断研究是否硬件闭环，并解释两张光场图背景亮度不同的原因",
        "primary": "科学知识",
        "secondary": ["图片类回答"],
        "tags": ["计算成像", "科研方法", "读图"],
        "style": "先给结论，再列出原文中的关键证据，区分离线训练与实时迭代；第二问直接解释仿真对数压缩与 CCD 实测造成的视觉差异。用户提到的图在分享页中未必可见。",
        "need_screenshot": "建议补截图（两张被讨论的图及讲解）",
    },
    {
        "id": "6b0b7cdd-fac4-83ea-adc1-3a164ba52115",
        "topic": "策划国内社会实践支队长经验的小红书结构，并指导 HTML 与配色",
        "primary": "日常交流",
        "secondary": ["图片类回答"],
        "tags": ["内容运营", "社会实践", "视觉设计", "小红书"],
        "style": "从内容逻辑到分页设计，再回应「做成 HTML」和「现有生成结果太丑」，给出明确的视觉方向（避免廉价卡片风）。含 DIL 与 AsyncImage，页面效果需截图保留。",
        "need_screenshot": "建议补截图（HTML/配色方案）",
    },
]


def load_json(sid: str) -> dict:
    return json.loads((JSON_DIR / f"{sid}.json").read_text(encoding="utf-8"))


def is_plumbing(msg: dict) -> bool:
    ctype = msg.get("content_type") or ""
    text = msg.get("text") or ""
    if ctype in ("thoughts", "reasoning_recap", "model_editable_context"):
        return True
    if not text.strip():
        return True
    if ctype == "code" or "code_message" in (msg.get("markers") or []):
        if any(h in text for h in BASH_HINTS):
            return True
    return False


def prose_messages(data: dict) -> list[dict]:
    out = []
    for m in data.get("visible_messages") or []:
        if m.get("role") not in ("user", "assistant"):
            continue
        if is_plumbing(m):
            continue
        out.append(m)
    return out


def headings_of(text: str) -> list[str]:
    return [ln.strip() for ln in (text or "").splitlines() if ln.startswith("#")]


def one_line(s: str, n: int = 80) -> str:
    s = re.sub(r"\s+", " ", (s or "")).strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def fmt_meta_list(items: list[str]) -> str:
    return "、".join(items) if items else "（无）"


def build_transcript(data: dict, case: dict) -> tuple[str, dict]:
    title = case.get("title_override") or data.get("title") or case["id"]
    url = data.get("share_url") or f"https://chatgpt.com/share/{case['id']}"
    prose = prose_messages(data)
    omitted = []
    for m in data.get("visible_messages") or []:
        if m.get("role") in ("user", "assistant") and is_plumbing(m):
            omitted.append(
                f"{m.get('role')}/{m.get('content_type') or 'text'}（{len(m.get('text') or '')} 字）"
            )

    stats = {
        "n_prose": len(prose),
        "n_user": sum(1 for m in prose if m["role"] == "user"),
        "n_assistant": sum(1 for m in prose if m["role"] == "assistant"),
        "chars": sum(len(m.get("text") or "") for m in prose),
        "omitted": omitted,
        "redacted": data.get("n_redacted_tool") or 0,
    }

    lines = [
        f"# {title}（可见对话原文）",
        "",
        f"来源：{url}",
        "",
        "以下为分享页中可见的用户与助手正文，**未改写**。工具输出若为 “The output of this plugin was redacted.” 已在提取记录中如实保留，不在此补造。内部命令探测类代码已从正文省略，见文末统计。",
        "",
    ]
    turn = 0
    for m in prose:
        if m["role"] == "user":
            turn += 1
            lines.append(f"## 第 {turn} 轮 · 用户")
        else:
            lines.append(f"## 第 {turn} 轮 · 助手" if turn else "## 助手")
        atts = m.get("attachments") or []
        if atts:
            names = ", ".join(
                str(a.get("name") or a) for a in atts if isinstance(a, dict) or True
            )
            lines.append("")
            lines.append(f"附件：{names}")
        lines.append("")
        lines.append(m.get("text") or "")
        lines.append("")

    if omitted or stats["redacted"]:
        lines.append("---")
        lines.append("")
        lines.append("## 提取统计（非正文）")
        lines.append("")
        if stats["redacted"]:
            lines.append(f"- 被遮挡的工具输出条数：{stats['redacted']}（原文均为 “The output of this plugin was redacted.”）")
        if omitted:
            lines.append(f"- 已从正文省略的可见非内容消息：{len(omitted)} 条（多为思考摘要或内部命令）。")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n", stats


def structure_summary(data: dict, prose: list[dict]) -> str:
    rows = ["| 轮次 | 角色 | 字数 | 提要 |", "| --- | --- | ---: | --- |"]
    turn = 0
    for m in prose:
        if m["role"] == "user":
            turn += 1
        hs = headings_of(m.get("text") or "")
        tip = " / ".join(hs[:4]) if hs else one_line(m.get("text") or "", 70)
        rows.append(f"| {turn} | {'用户' if m['role']=='user' else '助手'} | {len(m.get('text') or '')} | {tip} |")
    return "\n".join(rows)


def write_case(case: dict) -> dict:
    data = load_json(case["id"])
    title = case.get("title_override") or data.get("title") or case["id"]
    url = data.get("share_url") or f"https://chatgpt.com/share/{case['id']}"
    model = data.get("default_model_slug")
    model_s = model if model else "未在该分享页披露（Octane 前端）"
    fmt = data.get("html_format") or "unknown"
    markers = data.get("markers") or []
    prose = prose_messages(data)
    transcript, stats = build_transcript(data, case)
    long = stats["chars"] > LONG_CHAR_THRESHOLD or stats["n_prose"] > 10

    rel_case = f"{case['id']}.md"
    rel_tr = f"{case['id']}.transcript.md"
    (OUT_DIR / rel_tr).write_text(transcript, encoding="utf-8")

    visual_bits = []
    if case.get("screenshots"):
        visual_bits.append("已拷贝用户截图（见下）")
    if any("dil_genui" in m for m in markers):
        visual_bits.append("含 DIL 生成式界面（分享页多为 fallback 文本，渲染结果未必可见）")
    if any("AsyncImage" in m for m in markers):
        visual_bits.append("含 AsyncImage 组件标记")
    if any("inline_visualize_marker" in m or "visualize" in m for m in markers) or "inline_visualize_marker" in markers:
        visual_bits.append("正文中有 visualize 可视化标记")
    if any("inline_genui_marker" in m for m in markers) or "inline_genui_marker" in markers:
        visual_bits.append("正文中有 genui 标记")
    if data.get("n_redacted_tool"):
        visual_bits.append(f"工具输出被遮 {data['n_redacted_tool']} 条")
    user_img = any(
        "image_asset_pointer" in (m.get("text") or "") or "sediment://" in (m.get("text") or "")
        for m in data.get("visible_messages") or []
    )
    if user_img:
        visual_bits.append("用户消息含图片资源指针（分享页无法显示原图）")
    att_names = []
    for m in data.get("visible_messages") or []:
        for a in m.get("attachments") or []:
            if isinstance(a, dict) and a.get("name"):
                att_names.append(a["name"])
    if att_names:
        visual_bits.append("附件：" + "、".join(att_names))

    parts = [
        f"# {title}",
        "",
        f"- **分享链接**：{url}",
        f"- **标题**：{title}",
    ]
    if case.get("title_note"):
        parts.append(f"- **标题说明**：{case['title_note']}")
    parts.extend(
        [
            f"- **模型**：{model_s}",
            f"- **分享页格式**：{fmt}",
            f"- **主类**：{case['primary']}",
            f"- **次类**：{fmt_meta_list(case.get('secondary') or [])}",
            f"- **细类 / 学科与方面**：{fmt_meta_list(case.get('tags') or [])}",
            f"- **一句话话题**：{case['topic']}",
            f"- **可见轮次**：用户 {stats['n_user']} 轮，助手正文 {stats['n_assistant']} 段，合计约 {stats['chars']} 字",
            f"- **图文 / 交互 / 工具**：{'；'.join(visual_bits) if visual_bits else '未见明确图文或交互标记'}",
            f"- **截图需求**：{case.get('need_screenshot') or '待评估'}",
            "",
            "## 值得保留的风格特征",
            "",
            case["style"],
            "",
            "## 结构提要",
            "",
            structure_summary(data, prose),
            "",
        ]
    )
    if case.get("screenshots"):
        parts.append("## 用户保存的视觉风格截图")
        parts.append("")
        parts.append("以下图片由用户从原回答中截取，已按原文件拷贝，未做修改。它们代表希望保留的图文方式：清晰的概念对比图、大字号指标卡、条形图、并列流程卡。")
        parts.append("")
        for rel, cap in case["screenshots"]:
            parts.append(f"**{cap}**")
            parts.append("")
            parts.append(f"![{cap}]({rel})")
            parts.append("")
    if long:
        parts.append("## 完整原文")
        parts.append("")
        parts.append(f"对话较长，完整可见正文（未改写）见同目录 [{rel_tr}]({rel_tr})。")
        parts.append("")
    else:
        parts.append("## 可见对话原文")
        parts.append("")
        parts.append("以下正文未改写。更完整的提取统计见同目录 "
                     + f"[{rel_tr}]({rel_tr})。")
        parts.append("")
        turn = 0
        for m in prose:
            if m["role"] == "user":
                turn += 1
                parts.append(f"### 第 {turn} 轮 · 用户")
            else:
                parts.append(f"### 第 {turn} 轮 · 助手" if turn else "### 助手")
            parts.append("")
            parts.append(m.get("text") or "")
            parts.append("")

    (OUT_DIR / rel_case).write_text("\n".join(parts).rstrip() + "\n", encoding="utf-8")
    return {
        **case,
        "title": title,
        "url": url,
        "model": model_s,
        "fmt": fmt,
        "stats": stats,
        "visual": "；".join(visual_bits) if visual_bits else "无",
        "markers": markers,
        "path": f"examples/collected/{rel_case}",
        "transcript": f"examples/collected/{rel_tr}",
        "long": long,
    }


def write_index(rows: list[dict]) -> None:
    order = ["科学知识", "历史政治", "哲学讨论", "经济金融", "日常交流", "技术问题", "图片类回答", "复杂综合"]
    lines = [
        "# 已采集案例总表",
        "",
        "本表依据 ChatGPT 公开分享页的**实际提取结果**整理，不把未打开或提取失败的内容写成已读。对话共 **25** 则（链接去重后；其中一则曾被粘贴两次，只计一次）。",
        "",
        "分类沿用风格方案中的八个大类。一则可以有**主类**和**次类**，并另标更细的学科或话题。完整原文在 `examples/collected/` 下按分享 id 存放。",
        "",
        "## 按八大类一览",
        "",
        "| 大类 | 作为主类 | 作为次类 | 判断 |",
        "| --- | ---: | ---: | --- |",
    ]
    for cat in order:
        p = sum(1 for r in rows if r["primary"] == cat)
        s = sum(1 for r in rows if cat in (r.get("secondary") or []))
        if p + s == 0:
            judge = "空缺"
        elif cat == "图片类回答":
            judge = "多次作为图文能力出现；可保存的渲染截图几乎只有 1 则"
        elif cat == "复杂综合":
            judge = "只作为论文导读或长篇策划的次类，缺少独立的跨领域综合题"
        elif p == 0:
            judge = "仅以次类出现，主类仍空"
        elif p <= 2 and cat in ("历史政治", "哲学讨论", "经济金融"):
            judge = "明显偏少" if p <= 1 else "仍偏少"
        else:
            judge = "已有案例"
        lines.append(f"| {cat} | {p} | {s} | {judge} |")

    lines += [
        "",
        "## 全部案例",
        "",
        "| # | 标题 | 一句话话题 | 主类 | 次类 | 细类 | 模型 | 图文/工具 | 截图 | 文件 |",
        "| ---: | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for i, r in enumerate(rows, 1):
        lines.append(
            "| {i} | [{title}]({url}) | {topic} | {primary} | {sec} | {tags} | {model} | {vis} | {shot} | [{fn}]({fnrel}) |".format(
                i=i,
                title=r["title"].replace("|", "\\|"),
                url=r["url"],
                topic=r["topic"].replace("|", "\\|"),
                primary=r["primary"],
                sec=fmt_meta_list(r.get("secondary") or []),
                tags=fmt_meta_list(r.get("tags") or []),
                model=r["model"],
                vis=(r["visual"] or "").replace("|", "\\|"),
                shot=r.get("need_screenshot") or "",
                fn=r["id"][:8],
                fnrel=f"collected/{r['id']}.md",
            )
        )

    lines += [
        "",
        "## 说明",
        "",
        "- 部分分享页走的是经典 React Router 数据流，部分是 Octane/unauth-mweb 前端；后者通常**不披露模型名**，正文里的交互界面常以 DIL 代码 + fallback Markdown 形式出现，不等于已经保存了渲染后的图片。",
        "- 工具输出在分享页里经常被写成 “The output of this plugin was redacted.”，提取时如实记录，没有补造。",
        "- 用户为「引导阅读论文」（PLATO / 直觉物理）一则另外提供了 4 张截图，已放入 `collected/assets/`，并在对应案例中引用。这是目前唯一套完整保留下来的「对比图 / 大数字卡 / 条形图 / 并列流程卡」视觉样本。",
        "",
    ]
    (EXAMPLES_DIR / "INDEX.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


CATEGORY_FILES = {
    "科学知识": "science.md",
    "历史政治": "history.md",
    "哲学讨论": "philosophy.md",
    "经济金融": None,  # no dedicated file in the original tree
    "日常交流": "conversation.md",
    "技术问题": "technology.md",
    "图片类回答": "visualization.md",
    "复杂综合": None,
}


INTROS = {
    "science.md": """# 科学知识类范例

本文件收集科学知识类对话中特别值得保留的真实回答，用于少样本提示（Few-shot Prompting）。行为规范说明应该怎么做，这里的范例说明做成什么样才算好。

## 该类对话应保留的风格特征

| 对话类型 | 建议保留的特征 |
| --- | --- |
| 科学知识 | 原理解释、因果分析 |

具体把握时，优先看回答是否把「是什么」讲清楚，是否解释「为什么会发生」以及底层机制，是否在必要处给出反例与适用边界，而不是只给结论或名词解释。
""",
    "history.md": """# 历史政治类范例

本文件收集历史、政治类对话中特别值得保留的真实回答，用于少样本提示（Few-shot Prompting）。行为规范说明应该怎么做，这里的范例说明做成什么样才算好。

## 该类对话应保留的风格特征

| 对话类型 | 建议保留的特征 |
| --- | --- |
| 历史政治 | 客观性、多视角分析 |

具体把握时，优先看回答是否保持客观、是否从多个合理角度审视问题，是否区分已知事实、基于事实的分析与尚未证实的判断，而不是用单一叙事代替论证。
""",
    "philosophy.md": """# 哲学讨论类范例

本文件收集哲学讨论类对话中特别值得保留的真实回答，用于少样本提示（Few-shot Prompting）。行为规范说明应该怎么做，这里的范例说明做成什么样才算好。

## 该类对话应保留的风格特征

| 对话类型 | 建议保留的特征 |
| --- | --- |
| 哲学讨论 | 抽象思考、逻辑推演 |

具体把握时，优先看回答如何解释抽象概念、如何展开可核查的推导，以及如何在保持客观的同时表达对问题的理解，而不是用金句或表态代替论证。
""",
    "technology.md": """# 技术问题类范例

本文件收集技术问题类对话中特别值得保留的真实回答，用于少样本提示（Few-shot Prompting）。行为规范说明应该怎么做，这里的范例说明做成什么样才算好。

## 该类对话应保留的风格特征

| 对话类型 | 建议保留的特征 |
| --- | --- |
| 技术问题 | 专业深度、步骤与原理 |

具体把握时，优先看回答是否同时给出可执行步骤和原理说明，是否解释关键机制与边界条件，而不是只列操作清单或只谈抽象概念。
""",
    "conversation.md": """# 日常交流类范例

本文件收集日常交流类对话中特别值得保留的真实回答，用于少样本提示（Few-shot Prompting）。行为规范说明应该怎么做，这里的范例说明做成什么样才算好。

## 该类对话应保留的风格特征

| 对话类型 | 建议保留的特征 |
| --- | --- |
| 日常交流 | 自然感、语境理解 |

具体把握时，优先看回答是否自然、有交流感，是否理解表面问题背后的实际意图，是否避免机械化、客服式或模板化语言，以及如何在话题之间自然过渡。简单问题允许直接回答，不必强行写成长文。
""",
    "visualization.md": """# 图片类与视觉呈现范例

本文件收集图片类、图文混排、数据可视化或交互式呈现的真实回答，用于少样本提示（Few-shot Prompting）。行为规范说明应该怎么做，这里的范例说明做成什么样才算好。

导出的文本记录未必能够完整还原原来的交互界面，因此这类范例必须同时单独保存重要的图片、图表、交互页面或截图。

## 该类对话应保留的风格特征

| 对话类型 | 建议保留的特征 |
| --- | --- |
| 图片类回答 | 图文结构与视觉布局 |

用户明确表示喜欢以下图文方式，并已为「引导阅读论文」（PLATO / 直觉物理）一则提供截图：

- 清晰的概念对比图（如 Object-centric vs Flat）
- 大字号指标卡（如四宫格数据卡）
- 条形图（如带参考线的准确率对比）
- 并列流程卡（如两种表征的并排步骤）

具体把握时，优先看图文如何配合、视觉是否真正服务于理解、文字说明是否完整，以及在不能嵌入原生交互组件时，原来的回答是如何同时给出可视化和书面解释的。
""",
}


def update_example_stubs(rows: list[dict]) -> None:
    # map category -> rows where it is primary or secondary
    by = {k: [] for k in CATEGORY_FILES}
    for r in rows:
        by[r["primary"]].append((r, "主类"))
        for s in r.get("secondary") or []:
            if s in by:
                by[s].append((r, "次类"))

    for cat, fname in CATEGORY_FILES.items():
        if not fname:
            continue
        body = INTROS[fname]
        items = by.get(cat) or []
        body += "\n## 已采集的真实案例\n\n"
        if not items:
            body += "**当前这一大类还没有已采集案例。** 请勿撰写虚构的 ChatGPT 回答。需要补充的真实分享或导出文本，见 `INDEX.md` 与 `evals/USER_MATERIALS.md`。\n\n"
            body += "## 范例放置格式\n\n"
            body += "新的真实范例请按「用户问题 + ChatGPT 原回答 + 为什么这篇值得保留」写入 `collected/`，并在 `INDEX.md` 中登记，不要在此文件里编造示例。\n"
        else:
            body += "下列条目均来自用户提供的公开分享链接，正文见 `collected/`，**没有撰写虚构回答**。\n\n"
            body += "| 标题 | 话题 | 角色 | 说明 |\n| --- | --- | --- | --- |\n"
            for r, role in items:
                body += f"| [{r['title']}](collected/{r['id']}.md) | {r['topic']} | {role} | {r.get('need_screenshot') or ''} |\n"
            body += "\n完整分类总表见 [INDEX.md](INDEX.md)。\n"
            if cat == "图片类回答":
                body += "\n### 已保存的视觉样本（PLATO 论文导读）\n\n"
                body += "用户从原回答截取，已原样拷贝到 `collected/assets/`：\n\n"
                body += "- [Object-centric vs Flat 对比图](collected/assets/6b0cc9ac-object-centric-vs-flat.png)\n"
                body += "- [四宫格数据卡](collected/assets/6b0cc9ac-four-metric-cards.png)\n"
                body += "- [跨数据集泛化准确率条形图](collected/assets/6b0cc9ac-bar-chart-generalization.png)\n"
                body += "- [并列流程卡](collected/assets/6b0cc9ac-parallel-process-cards.png)\n"
        (EXAMPLES_DIR / fname).write_text(body, encoding="utf-8")


def patch_visualization_md() -> None:
    p = ROOT / "VISUALIZATION.md"
    text = p.read_text(encoding="utf-8")
    section = """

## 已确认的用户视觉偏好

用户明确表示喜欢「这种贴图展示」，并以「引导阅读论文」（Piloto et al., 2022，PLATO 与直觉物理）中的截图为样本。偏好可以概括为：

- **清晰的概念对比图**，而不是装饰性插图。
- **大字号指标卡**（关键数字一眼可见）。
- **条形图**等数据图，必要时带参考线。
- **并列流程卡**，用来对比两条机制或两条路线。

这些截图已原样保存在 `examples/collected/assets/`，并在 `examples/collected/6b0cc9ac-7334-83ea-a0ce-19b2aaeb244d.md` 中引用。其他分享里若出现同类生成式界面，分享页往往只留下文本或被遮挡的工具输出，需要另行截图才能进入风格语料库。

视觉信息必须服务于理解，不作为无意义的装饰。优先提供真实、准确且与主题直接相关的图片；无法获取真实图片或无法还原原界面时，应明确说明，不得伪造来源。
"""
    if "已确认的用户视觉偏好" in text:
        # replace from the heading to end
        text = re.split(r"\n## 已确认的用户视觉偏好\n", text, maxsplit=1)[0] + section
    else:
        text = text.rstrip() + section
    p.write_text(text, encoding="utf-8")


def patch_readme(n: int) -> None:
    p = ROOT / "README.md"
    text = p.read_text(encoding="utf-8")
    # update 当前进度 section if present
    new_progress = f"""## 当前进度

骨架已经完成，行为规范、评分标准、通用测试题和材料清单已经写入本目录。

已从用户提供的 ChatGPT 公开分享链接中提取并分类 **{n}** 则独立对话（去重后），案例与总表见 `examples/collected/` 与 `examples/INDEX.md`。其中一则补入了用户截取的 4 张视觉样本。目标是 30—100 则，且八大类和部分个人关注领域仍有缺口，详见总表。

尚未写入任何用户机器上的 Codex 配置（包括 `AGENTS.md` 与 `config.toml`）。在用户明确指定要写入的机器并同意之前，不会改动那些电脑上的任何文件。
"""
    if "## 当前进度" in text:
        text = re.sub(r"## 当前进度\n.*?(?=\n## )", new_progress + "\n", text, count=1, flags=re.S)
        p.write_text(text, encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "assets").mkdir(exist_ok=True)
    rows = [write_case(c) for c in CASES]
    write_index(rows)
    update_example_stubs(rows)
    patch_visualization_md()
    patch_readme(len(rows))
    print(f"wrote {len(rows)} cases")
    for r in rows:
        print(r["id"][:13], r["title"], "chars", r["stats"]["chars"], "long" if r["long"] else "inline")


if __name__ == "__main__":
    main()
