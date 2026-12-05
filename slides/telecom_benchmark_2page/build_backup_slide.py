# -*- coding: utf-8 -*-
"""Build 2-page Backup slides (HTML + PDF + 100% native editable B&W PPTX with Huawei-red panel headers):
- Backup 1: Complete Orthogonal Construction Factor Matrix (Excel Table 1: 25 Storyline + Table 2: Intent Expression + Table 4: 21 Interaction Modes & 6 User Personas) in crisp card-matrix style
- Backup 2: Detailed End-to-End Real Pipeline Walkthrough (USER_004 from batch_01_minimal_6u) with explicit 4-dim semantic audit & reverse-faithfulness criteria (no numeric score hype)
"""
from __future__ import annotations

import html
import logging
import pathlib
import re
import subprocess
import sys

import pymupdf as fitz

BASE = pathlib.Path(__file__).resolve().parent
REPO = BASE.parent.parent
OUT = BASE / "output"
LAVISH = REPO / ".lavish"
TEMPLATE_PPTX = LAVISH / "fused_profile_and_evaluation_huawei_ppt.pptx"
HW_LOGO = REPO / ".agents" / "skills" / "huawei-html-ppt" / "assets" / "huawei-logo.png"

sys.path.insert(0, str(BASE.parent / "benchmark_insights" / "scripts"))
from pptx_engine import DeckBuilder, SlideBuilder, _para_xml, emu  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

HW_RED = "C00000"
INK = "111111"
MUTED = "666666"
PANEL = "F4F5F7"

# Backup 1: Complete Orthogonal Construction Factors from Excel Table 1 (25), Table 2 (28+6), Table 4 (21+6)
# Item tuple: (label, is_key_red_accent)
BACKUP_1_MATRIX = {
    "eyebrow": "Backup 1 · 电信网络保障场景 · 正交构造因子清单（表 1 / 表 2 / 表 4）",
    "title": "附录一：完整正交构造因子矩阵——业务故事线、意图表达与交互模式",
    "labels": ["思路", "价值"],
    "summary": [
        "全部因子源自电信网络保障场景统一设计表（表 1 故事线、表 2 意图表达、表 4 交互模式），将长程历史、自然语言表达与多轮交互拆为独立可配置的因子项。",
        "以 [[25 类业务故事线 × 36 种意图表达 × 21 种交互模式]]（配 [[6 类用户性格白名单]]）正交组合，按需增删即可重跑，系统覆盖冷启到熟客、双源对齐、模糊抱怨与抗噪收口。"
    ],
    "panels": [
        {
            "title": "一、25 类业务故事线因子（表 1）",
            "width_ratio": 1.06,
            "groups": [
                ("时间规模与主支线拓扑", [
                    ("基础时间跨度(2周~6月)", False),
                    ("事件节点规模", False),
                    ("事件疏密分布", False),
                    ("主支线结构与穿插", False),
                    ("支线触发(出差/赛事等)", True),
                    ("支线归宿(回退/迁移)", False),
                ]),
                ("跨期演化与双源配比", [
                    ("偏好跨期变化趋势", True),
                    ("跨会话经验因果链", False),
                    ("单据与会话配比(≥65%)", True),
                    ("4 种双源配合形态", False),
                    ("历史证据回溯间隔", False),
                ]),
                ("画像属性与时空规律", [
                    ("职业与行为原型", False),
                    ("套餐与 MOS 保障基线", True),
                    ("常用应用与时长基线", False),
                    ("基站-场所位置粒度隔离", True),
                    ("活跃时段与周期浮动", False),
                    ("上下行流量方向特征", False),
                ]),
                ("网络状态与三类记忆埋点", [
                    ("核心参数目标与底线", False),
                    ("覆盖环境/制式与切片", False),
                    ("单据运行结果与异常", False),
                    ("双源冲突裁决机制", True),
                    ("重复成习惯与个性化表达", True),
                    ("作用域与临时有效期回退", True),
                    ("非偏好噪声类型与占比", False),
                    ("多轮交互经验沉淀", False),
                ]),
            ],
        },
        {
            "title": "二、36 种意图表达变体（表 2）",
            "width_ratio": 1.14,
            "groups": [
                ("三要素组合变体", [
                    ("单业务基础要素", False),
                    ("同类双开/前后台并发", True),
                    ("起止与时长互推(4类)", False),
                    ("历史单据时间平移", False),
                    ("区间/单向/极致参数", False),
                    ("多指标底线互斥权衡", False),
                    ("相对历史规格比较级", True),
                ]),
                ("精确完整与语用变体", [
                    ("标准词汇与简单语法", False),
                    ("复杂语法结构(5类)", False),
                    ("跨意图否定(“开A留B”)", True),
                    ("词汇/句法与情绪变体", False),
                    ("补偿/委婉/背景/催促", False),
                    ("假设咨询与执行区分", True),
                    ("上下文复用/增量/反馈", False),
                    ("跨通道后台单据指代", True),
                ]),
                ("表述模糊与错误越界", [
                    ("轻度模糊(简称/简时间)", False),
                    ("个性化表达映射解码", True),
                    ("中/重度模糊归并处理", False),
                    ("无指令词抱怨隐式诉求", True),
                    ("对象/时间/参数错误", False),
                    ("超套餐 MOS 规则错误", True),
                    ("闲聊/情绪反语/邻近域外", True),
                ]),
                ("缺槽多意图与双模态规范", [
                    ("单/多字段缺失(6类)", False),
                    ("非关键字段精简省略", False),
                    ("单句独立多意图并列", False),
                    ("70% 自然语言去书面腔", True),
                    ("可控错别字与高发共现", False),
                    ("30% 3GPP 半结构化", True),
                ]),
            ],
        },
        {
            "title": "三、21 种交互模式 × 6 类性格（表 4）",
            "width_ratio": 1.0,
            "groups": [
                ("单轮直通", [
                    ("直接解析", False),
                    ("单轮多意图", False),
                    ("单轮记忆依赖", True),
                    ("问候/域外引导收口", False),
                    ("业务咨询不触发执行", True),
                ]),
                ("双轮澄清与协商", [
                    ("参数补全", False),
                    ("歧义消除(候选轻确认)", False),
                    ("错误或冲突修复", False),
                    ("增加意图", False),
                    ("参数修改", False),
                    ("套餐约束协商", True),
                    ("优先级确定", False),
                    ("意图撤销", False),
                    ("隐式诉求主动提议", True),
                    ("历史记录冲突确认", False),
                    ("半闲聊拉回与 2 轮熔断", True),
                ]),
                ("多轮复合收敛", [
                    ("补充 - 确认", False),
                    ("补充 - 纠错", False),
                    ("记忆冲突处理", False),
                    ("澄清中反问规则再决策", True),
                    ("中途改口与动态重算", True),
                ]),
                ("6 类模拟用户性格（白名单配对）", [
                    ("精确配合型", False),
                    ("连续模糊挤牙膏型", False),
                    ("连续跑题型", True),
                    ("自相矛盾型", True),
                    ("错误前提型", False),
                    ("甩手拒答型", False),
                ]),
            ],
        },
    ],
}

# Backup 2: Detailed, concrete USER_004 walkthrough (zero tables, no numeric score hype, explicit 4-dim audit rubric)
BACKUP_2_DATA = {
    "eyebrow": "Backup 2 · 真实流水线全链路样例 · batch_01_minimal_6u",
    "title": "附录二：单用户全链路真实构造样例（USER_004 · 高校研究生）",
    "labels": ["画像", "闭环"],
    "summary": [
        "脱敏样本 [[USER_004]]（中活跃 · [[高校研究生]] · 标准档 MOS≥2.5 · [[爱吐槽跑题型]]，Eval 分区）；常驻基站关联 [[4600040380A↔实验室工位]]、[[4600040386A↔宿舍书桌]]；简称：腾讯会议→“视频例会”、B站、农药、素材盘。",
        "全流程产出 [[26 条历史事件]]（网元单据 20 + 对话 4 + 半结构化 2）与 [[8 道考题]]（自然语言 6 + 半结构化 2），经硬检、重载隔离、换模型[[四维语义抽检]]与[[原文反向核验]]全项通过。"
    ],
    "top_cards": [
        {
            "title": "① 派题反推 5 个演化模块（②③）",
            "bullets": [
                "先锁定 [[8 道考题]]（含熟客直出、多意图、否定保护、隐式抱怨跑题、纯咨询反例、超限协商）",
                "反向激活 [[5 个真实演化模块]]：",
                "  · 常用习惯与“视频例会”个性化表达建立",
                "  · 优酷纯咨询 + 2–3 分钟微信短时单防误写",
                "  · 对话收紧覆盖旧规格 & [[7 天临时改钉钉]]",
                "  · 抖音开/看播二选一确认 & 作废“切 4G”建议",
            ],
        },
        {
            "title": "② 记忆真值四时间锚点演进脉络（④）",
            "stages": [
                ("01-19 阶段一", "单据+对话建立实验室腾讯会议 [[720P/50ms]]（业务规则校验）与“视频例会”映射"),
                ("01-23 临时生效", "宿舍 4G 弱信号卡顿→[[7 天临时改钉钉]]，沉淀“弱信号降一档、5G 满格禁用”经验"),
                ("01-29 到期回退", "宿舍 7 天临时改钉钉过期失效，状态自动回退原习惯基线，旧临时项标为过期"),
                ("02-11 期末快照", "用户推翻“波动切回 4G”使其[[作废]]；固化抖音开/看播澄清经验，汇总 26 条情景记忆"),
            ],
        },
    ],
    "bottom_cards": [
        {
            "title": "③ 三类历史载体真实落盘片段（⑤ · 共 26 条）",
            "items": [
                ("网元单据 · 20 条 (76.9%，仅基站号无地名)", "正常单：01-11 14:03–15:03 cell_id=4600040380A 腾讯会议 60m（同步记运行与上报时间）；噪音单：01-15 微信语音 3m、01-23 并行单 2m、4G 弱覆盖卡顿单"),
                ("自然对话 · 4 段 (仅地名无基站)", "01-19 优酷“先问问暂不开”（不入库）· 01-21 宿舍 7 天改钉钉+声明 5G 满格不降画质 · 01-30 抖音确认开播 · 01-31 作废“切 4G 备用”"),
                ("3GPP 半结构化 · 2 段 (标准 8 字段 JSON)", '{"Intent ID":"UE_STAGEA_n05","Object":"视频例会·视频会议","Constraint":"实验室工位 14:00-15:00"}'),
            ],
        },
        {
            "title": "④ 8 道真实考题覆盖节选（⑥ · 双模态 + 正反例）",
            "items": [
                ("熟客直出（中途锚点） & 程序经验（期末）", "“下午 1–2 点实验室视频例会，[[老样子就行]]”→单轮命中腾讯会议 720P/50ms；“下午抖音老卡咋整？”→追问开播还是看播"),
                ("隐式抱怨+跑题 & 跨意图否定保护", "“B 站老转圈…[[对了食堂麻辣香锅太咸了]]，咋顺畅点？”→提议方案且不丢槽；“保钉钉 720P，[[别动腾讯会议安排]]”→开新不改旧"),
                ("跨时段多意图 & 3GPP 半结构化协商/反例", "单句“下午实验室腾讯会议 + 晚宿舍打三角洲行动”拆分；3GPP 8 键 JSON 优酷保障（检验纯咨询未误写与超套餐协商降档）"),
            ],
        },
        {
            "title": "⑤ 四重质检具体核查口径（⑥ · 不唯分数看实项）",
            "checks": [
                ("确定性硬检", "时间单调不重叠、MOS 合规、单据 ≥65% 零地名、噪音零污染"),
                ("重载防泄题", "写盘后强制磁盘重载，全树扫描 20 项禁用键，考卷答案物理隔离"),
                ("换模型 4 维抽检", "[[①题意清晰]]（结合记忆唯一还原）· [[②表达自然]]（无底层字段/术语）· [[③防答案泄露]]（首轮不漏隐藏槽位）· [[④答案一致]]（问句/交互/模拟规则与标准答案对齐）"),
                ("原文反向核验", "只读单据与对话，核查[[可推导性]]（无捏造）与[[完整性]]（无遗漏）"),
            ],
        },
    ],
}


def parse_runs(text: str, pt: float, base_bold: bool = False, base_color: str = INK) -> list[tuple[str, float, bool, str]]:
    out: list[tuple[str, float, bool, str]] = []
    for part in re.split(r"(\[\[.*?\]\])", text):
        if not part:
            continue
        if part.startswith("[[") and part.endswith("]]"):
            out.append((part[2:-2], pt, True, HW_RED))
        else:
            out.append((part, pt, base_bold, base_color))
    return out or [(text, pt, base_bold, base_color)]


def hl_html(text: str) -> str:
    esc = html.escape(text).replace("\n", "<br/>")
    return re.sub(r"\[\[(.*?)\]\]", r'<span class="hl">\1</span>', esc)


def add_bw_table(
    sb: SlideBuilder,
    x: float, y: float, w: float, h: float,
    headers: list[str], rows: list[list[str]], col_ratios: list[float],
    font_pt: float = 8.0,
) -> None:
    """Insert a crisp black-border, pure-white-fill native OOXML table with strict schema child order."""
    sid = sb._alloc_id()
    total_r = sum(col_ratios)
    col_emus = [int(round(emu(w) * (r / total_r))) for r in col_ratios]
    col_emus[-1] += emu(w) - sum(col_emus)
    grid_xml = "".join(f'<a:gridCol w="{cw}"/>' for cw in col_emus)

    hdr_h = emu(0.28)
    body_h = max(emu(0.30), int((emu(h) - hdr_h) / max(1, len(rows))))

    def make_ln(tag: str, lw: int) -> str:
        return (
            f'<a:{tag} w="{lw}" cap="flat" cmpd="sng" algn="ctr">'
            f'<a:solidFill><a:srgbClr val="{INK}"/></a:solidFill>'
            f'<a:prstDash val="solid"/></a:{tag}>'
        )

    def cell_xml(text: str, is_hdr: bool, is_col0: bool, is_last_row: bool) -> str:
        lines = text.split("\n")
        p_xmls = []
        for ln in lines:
            runs = parse_runs(ln, font_pt + (0.2 if is_hdr else 0.0), base_bold=(is_hdr or is_col0), base_color=INK)
            for t, *_ in runs:
                sb._record_text(t)
            p_xmls.append(_para_xml(runs, align="ctr" if (is_hdr and is_col0) else "l", line_spc_pct=112000, spc_aft_pt=1.0))
        top_w = 15875 if is_hdr else 9525
        bot_w = 15875 if (is_hdr or is_last_row) else 9525
        bdr = make_ln("lnL", 9525) + make_ln("lnR", 9525) + make_ln("lnT", top_w) + make_ln("lnB", bot_w)
        return (
            f'<a:tc><a:txBody><a:bodyPr wrap="square" anchor="ctr"/><a:lstStyle/>{"".join(p_xmls)}</a:txBody>'
            f'<a:tcPr marL="45000" marR="45000" marT="26000" marB="26000" anchor="ctr">'
            f'{bdr}<a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:tcPr></a:tc>'
        )

    tr_xmls = [f'<a:tr h="{hdr_h}">{"".join(cell_xml(hd, True, ci == 0, False) for ci, hd in enumerate(headers))}</a:tr>']
    for ri, row in enumerate(rows):
        is_last = ri == len(rows) - 1
        rcells = "".join(cell_xml(val, False, ci == 0, is_last) for ci, val in enumerate(row))
        tr_xmls.append(f'<a:tr h="{body_h}">{rcells}</a:tr>')

    sb.shapes.append(
        f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{sid}" name="Table {sid}"/>'
        f'<p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
        f'<p:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></p:xfrm>'
        f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
        f'<a:tbl><a:tblPr firstRow="1" bandRow="0"/><a:tblGrid>{grid_xml}</a:tblGrid>'
        f'{"".join(tr_xmls)}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>'
    )


def _add_slide_chrome_pptx(sb: SlideBuilder, eyebrow: str, title: str, labels: list[str], summary: list[str], footer_label: str) -> None:
    sb.add_textbox(7.2, 0.08, 5.71, 0.24, [
        {"runs": [(eyebrow, 8.5, False, MUTED)], "align": "r", "spc_aft": 0.0}
    ], pad=(0.02, 0.0, 0.02, 0.0))
    sb.add_textbox(0.42, 0.24, 12.49, 0.44, [
        {"runs": [(title, 18.6, True, HW_RED)], "spc_aft": 0.0}
    ], anchor="ctr", pad=(0.02, 0.0, 0.02, 0.0))
    sb.add_rect(0.42, 0.72, 12.49, 0.025, fill=HW_RED)

    pair_w = (12.49 - 0.18) / 2.0
    for i in range(2):
        px = 0.42 + i * (pair_w + 0.18)
        sb.add_rect(px, 0.85, pair_w, 0.80, fill=PANEL)
        sb.add_rect(px, 0.85, 0.40, 0.80, fill=HW_RED)
        vert_label = "\n".join(list(labels[i]))
        sb.add_textbox(px, 0.85, 0.40, 0.80, [
            {"runs": [(vert_label, 11.8, True, "FFFFFF")], "align": "ctr", "spc_aft": 0.0, "line_spc": 105000}
        ], anchor="ctr", pad=(0.02, 0.02, 0.02, 0.02))
        sb.add_textbox(px + 0.46, 0.87, pair_w - 0.52, 0.76, [
            {"runs": parse_runs(summary[i], 9.9, False, INK), "spc_aft": 0.0, "line_spc": 114000}
        ], anchor="ctr", pad=(0.04, 0.02, 0.04, 0.02))

    sb.add_textbox(0.42, 7.06, 5.0, 0.28, [
        {"runs": [(footer_label, 8.5, False, MUTED)], "align": "l", "spc_aft": 0.0}
    ], anchor="ctr", pad=(0.0, 0.0, 0.0, 0.0))
    if HW_LOGO.exists():
        sb.add_image(11.75, 7.02, 1.16, 0.32, HW_LOGO)


def render_backup_pptx(sb: SlideBuilder, footer_label: str = "Backup 01    Huawei Confidential") -> None:
    """Backup 1: Native editable card-matrix of Excel Table 1 (25) + Table 2 (28) + Table 4 (21+6)."""
    spec = BACKUP_1_MATRIX
    _add_slide_chrome_pptx(sb, spec["eyebrow"], spec["title"], spec["labels"], spec["summary"], footer_label)

    panels = spec["panels"]
    tot_r = sum(p["width_ratio"] for p in panels)
    gap = 0.14
    avail_w = 12.49 - gap * 2
    cur_x = 0.42
    frame_y = 1.88
    frame_h = 5.05

    for pnl in panels:
        w = avail_w * (pnl["width_ratio"] / tot_r)
        sb.add_rect(cur_x, frame_y, w, frame_h, fill="FFFFFF", line_color=INK, line_pt=1.0)
        title_txt = pnl["title"]
        title_w = min(w - 0.14, max(2.4, len(title_txt) * 0.16))
        sb.add_textbox(cur_x + 0.10, frame_y - 0.13, title_w, 0.26, [
            {"runs": [(title_txt, 10.8, True, HW_RED)], "spc_aft": 0.0}
        ], fill="FFFFFF", anchor="ctr", pad=(0.04, 0.0, 0.04, 0.0))

        groups = pnl["groups"]
        n_grp = len(groups)
        n_card_rows = sum((len(items) + 1) // 2 for _, items in groups)
        inner_y = frame_y + 0.17
        inner_h = frame_h - 0.24
        grp_h = 0.19
        grp_gap = 0.045
        row_gap = 0.032
        rem = inner_h - n_grp * (grp_h + grp_gap) - (n_card_rows - n_grp) * row_gap
        card_h = min(0.28, rem / max(1, n_card_rows))

        col_gap = 0.06
        card_w = (w - 0.18 - col_gap) / 2.0
        y = inner_y
        pt = 7.2

        for gname, items in groups:
            sb.add_rect(cur_x + 0.09, y, w - 0.18, grp_h, fill="F2F2F2", line_color=None)
            sb.add_rect(cur_x + 0.09, y, 0.04, grp_h, fill=INK)
            sb.add_textbox(cur_x + 0.16, y, w - 0.28, grp_h, [
                {"runs": [(gname, 7.5, True, INK)], "spc_aft": 0.0}
            ], anchor="ctr", pad=(0.01, 0.0, 0.01, 0.0))
            y += grp_h + 0.025

            for i, (iname, is_red) in enumerate(items):
                c = i % 2
                r = i // 2
                cx = cur_x + 0.09 + c * (card_w + col_gap)
                cy = y + r * (card_h + row_gap)
                sb.add_rect(cx, cy, card_w, card_h, fill="FFFFFF", line_color=INK, line_pt=0.7, rounded=True)
                sb.add_rect(cx, cy, 0.04, card_h, fill=HW_RED if is_red else INK)
                sb.add_textbox(cx + 0.06, cy, card_w - 0.08, card_h, [
                    {"runs": [(iname, pt, is_red, HW_RED if is_red else INK)], "spc_aft": 0.0, "line_spc": 102000}
                ], anchor="ctr", pad=(0.01, 0.0, 0.01, 0.0))
            y += ((len(items) + 1) // 2) * (card_h + row_gap) + (grp_gap - row_gap)
        cur_x += w + gap


def _add_arrow_pptx(sb: SlideBuilder, x1: float, y1: float, x2: float, y2: float) -> None:
    sid = sb._alloc_id()
    ox, oy = min(x1, x2), min(y1, y2)
    cx, cy = abs(x2 - x1), abs(y2 - y1)
    attrs = ""
    if x2 < x1:
        attrs += ' flipH="1"'
    if y2 < y1:
        attrs += ' flipV="1"'
    sb.shapes.append(
        f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{sid}" name="Arrow {sid}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
        f'<p:spPr><a:xfrm{attrs}><a:off x="{emu(ox)}" y="{emu(oy)}"/><a:ext cx="{emu(cx)}" cy="{emu(cy)}"/></a:xfrm>'
        f'<a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
        f'<a:ln w="19050"><a:solidFill><a:srgbClr val="{INK}"/></a:solidFill>'
        f'<a:tailEnd type="triangle" w="med" len="med"/></a:ln></p:spPr></p:cxnSp>'
    )


def render_backup2_pptx(sb: SlideBuilder, footer_label: str = "Backup 02    Huawei Confidential") -> None:
    """Backup 2: Detailed zero-table visual flow cards + 4-stage timeline + real carriers/probes/4-dim QC rubric."""
    d = BACKUP_2_DATA
    _add_slide_chrome_pptx(sb, d["eyebrow"], d["title"], d["labels"], d["summary"], footer_label)

    ty, th = 1.88, 1.98
    c1_x, c1_w = 0.42, 4.02
    sb.add_rect(c1_x, ty, c1_w, th, fill="FFFFFF", line_color=INK, line_pt=1.0)
    sb.add_textbox(c1_x + 0.12, ty - 0.13, 2.85, 0.25, [
        {"runs": [(d["top_cards"][0]["title"], 10.6, True, HW_RED)], "spc_aft": 0.0}
    ], fill="FFFFFF", anchor="ctr", pad=(0.04, 0.0, 0.04, 0.0))
    c1_paras = [
        {"runs": parse_runs(b, 7.9, False, INK), "spc_aft": 1.6, "line_spc": 112000}
        for b in d["top_cards"][0]["bullets"]
    ]
    sb.add_textbox(c1_x + 0.09, ty + 0.16, c1_w - 0.18, th - 0.20, c1_paras, anchor="t", pad=(0.03, 0.02, 0.03, 0.02))

    _add_arrow_pptx(sb, c1_x + c1_w + 0.03, ty + th / 2, 4.72, ty + th / 2)

    c2_x, c2_w = 4.75, 8.16
    sb.add_rect(c2_x, ty, c2_w, th, fill="FFFFFF", line_color=INK, line_pt=1.0)
    sb.add_textbox(c2_x + 0.12, ty - 0.13, 3.40, 0.25, [
        {"runs": [(d["top_cards"][1]["title"], 10.6, True, HW_RED)], "spc_aft": 0.0}
    ], fill="FFFFFF", anchor="ctr", pad=(0.04, 0.0, 0.04, 0.0))

    stages = d["top_cards"][1]["stages"]
    sgap = 0.16
    sw = (c2_w - 0.24 - sgap * 3) / 4.0
    sy, sh = ty + 0.22, th - 0.32
    for idx, (st_hdr, st_body) in enumerate(stages):
        sx = c2_x + 0.12 + idx * (sw + sgap)
        sb.add_rect(sx, sy, sw, sh, fill="FFFFFF", line_color=INK, line_pt=0.9, rounded=True)
        sb.add_rect(sx, sy, sw, 0.28, fill="F2F2F2", line_color=INK, line_pt=0.9)
        sb.add_textbox(sx, sy, sw, 0.28, [
            {"runs": [(st_hdr, 8.4, True, HW_RED if idx in (1, 3) else INK)], "align": "ctr", "spc_aft": 0.0}
        ], anchor="ctr", pad=(0.02, 0.0, 0.02, 0.0))
        sb.add_textbox(sx + 0.04, sy + 0.31, sw - 0.08, sh - 0.34, [
            {"runs": parse_runs(st_body, 7.6, False, INK), "spc_aft": 0.0, "line_spc": 113000}
        ], anchor="t", pad=(0.02, 0.02, 0.02, 0.02))
        if idx < 3:
            _add_arrow_pptx(sb, sx + sw + 0.02, sy + sh / 2, sx + sw + sgap - 0.02, sy + sh / 2)

    by, bh = 4.06, 2.88
    bgap = 0.16
    bw_ratios = [1.05, 1.07, 0.96]
    tot_b = sum(bw_ratios)
    b_avail = 12.49 - bgap * 2
    bx = 0.42

    for idx, (card, ratio) in enumerate(zip(d["bottom_cards"], bw_ratios)):
        cw = b_avail * (ratio / tot_b)
        sb.add_rect(bx, by, cw, bh, fill="FFFFFF", line_color=INK, line_pt=1.0)
        tw = min(cw - 0.14, max(2.4, len(card["title"]) * 0.16))
        sb.add_textbox(bx + 0.10, by - 0.13, tw, 0.25, [
            {"runs": [(card["title"], 10.6, True, HW_RED)], "spc_aft": 0.0}
        ], fill="FFFFFF", anchor="ctr", pad=(0.04, 0.0, 0.04, 0.0))

        if "items" in card:
            items = card["items"]
            igap = 0.07
            ih = (bh - 0.28 - igap * (len(items) - 1)) / len(items)
            iy = by + 0.18
            for tag, desc in items:
                sb.add_rect(bx + 0.09, iy, cw - 0.18, ih, fill="F8F9FA" if idx == 0 else "FFFFFF", line_color=INK, line_pt=0.75, rounded=True)
                sb.add_rect(bx + 0.09, iy, 0.05, ih, fill=HW_RED if idx == 1 else INK)
                paras = [
                    {"runs": [(tag, 7.9, True, HW_RED if idx == 1 else INK)], "spc_aft": 1.0, "line_spc": 106000},
                    {"runs": parse_runs(desc, 7.4, False, INK), "spc_aft": 0.0, "line_spc": 111000},
                ]
                sb.add_textbox(bx + 0.16, iy + 0.02, cw - 0.26, ih - 0.04, paras, anchor="ctr", pad=(0.02, 0.01, 0.02, 0.01))
                iy += ih + igap
        else:
            # 4 concrete QC check cards (giving the 4-dim semantic audit card extra height!)
            checks = card["checks"]
            weights = [0.85, 0.85, 1.85, 0.95]
            cgap = 0.06
            usable = bh - 0.28 - cgap * (len(checks) - 1)
            cy = by + 0.18
            for (cname, cdesc), wt in zip(checks, weights):
                ch = usable * (wt / sum(weights))
                is_four_dim = "4 维" in cname
                sb.add_rect(bx + 0.09, cy, cw - 0.18, ch, fill="FFFFFF", line_color=INK, line_pt=0.75, rounded=True)
                sb.add_rect(bx + 0.09, cy, 0.05, ch, fill=HW_RED if is_four_dim else INK)
                paras = [
                    {"runs": [(cname, 8.0, True, HW_RED if is_four_dim else INK)], "spc_aft": 1.0, "line_spc": 106000},
                    {"runs": parse_runs(cdesc, 7.4, False, INK), "spc_aft": 0.0, "line_spc": 111000},
                ]
                sb.add_textbox(bx + 0.16, cy + 0.02, cw - 0.26, ch - 0.04, paras, anchor="ctr", pad=(0.02, 0.01, 0.02, 0.01))
                cy += ch + cgap
        bx += cw + bgap


def _backup1_html(logo_uri: str) -> str:
    spec = BACKUP_1_MATRIX
    pnl_htmls = []
    for p_idx, pnl in enumerate(spec["panels"]):
        grp_htmls = []
        for gname, items in pnl["groups"]:
            cards = [
                f'<div class="fcard {"key" if is_red else ""}"><span>{html.escape(iname)}</span></div>'
                for iname, is_red in items
            ]
            grp_htmls.append(
                f'<div class="mgrp"><div class="mgrp-h">{html.escape(gname)}</div>'
                f'<div class="mgrid p{p_idx}">{"".join(cards)}</div></div>'
            )
        pnl_htmls.append(f"""
        <section class="frame mpnl" style="flex:{pnl['width_ratio']}">
          <h2>{html.escape(pnl['title'])}</h2>
          <div class="mbody">{''.join(grp_htmls)}</div>
        </section>""")
    return f"""
<div class="slide">
  <div class="eyebrow">{html.escape(spec['eyebrow'])}</div>
  <h1>{html.escape(spec['title'])}</h1>
  <div class="head-rule"></div>
  <div class="summary">
    <div class="pair"><strong>{html.escape(spec['labels'][0])}</strong><p>{hl_html(spec['summary'][0])}</p></div>
    <div class="pair"><strong>{html.escape(spec['labels'][1])}</strong><p>{hl_html(spec['summary'][1])}</p></div>
  </div>
  <div class="cols">{''.join(pnl_htmls)}</div>
  <div class="footer"><span>Backup 01 &nbsp;&nbsp;&nbsp; Huawei Confidential</span>{f'<img src="{logo_uri}" alt="Huawei"/>' if logo_uri else ''}</div>
</div>"""


def _backup2_html(logo_uri: str) -> str:
    d = BACKUP_2_DATA
    c1_lis = "".join(f"<li>{hl_html(b)}</li>" for b in d["top_cards"][0]["bullets"])
    stage_cards = []
    for idx, (sh, sb_txt) in enumerate(d["top_cards"][1]["stages"]):
        cls = "st-hdr red" if idx in (1, 3) else "st-hdr"
        stage_cards.append(f'<div class="stage-box"><div class="{cls}">{html.escape(sh)}</div><p>{hl_html(sb_txt)}</p></div>')
        if idx < 3:
            stage_cards.append('<div class="stage-arr">→</div>')

    b0_items = "".join(
        f'<div class="mini-card gray"><div class="mc-tag">{html.escape(t)}</div><div class="mc-desc">{hl_html(desc)}</div></div>'
        for t, desc in d["bottom_cards"][0]["items"]
    )
    b1_items = "".join(
        f'<div class="mini-card red-left"><div class="mc-tag red">{html.escape(t)}</div><div class="mc-desc">{hl_html(desc)}</div></div>'
        for t, desc in d["bottom_cards"][1]["items"]
    )
    weights = [0.85, 0.85, 1.85, 0.95]
    b2_checks = "".join(
        f'<div class="mini-card {"red-left" if "4 维" in k else ""}" style="flex:{wt}">'
        f'<div class="mc-tag {"red" if "4 维" in k else ""}">{html.escape(k)}</div>'
        f'<div class="mc-desc">{hl_html(desc)}</div></div>'
        for (k, desc), wt in zip(d["bottom_cards"][2]["checks"], weights)
    )

    return f"""
<div class="slide">
  <div class="eyebrow">{html.escape(d['eyebrow'])}</div>
  <h1>{html.escape(d['title'])}</h1>
  <div class="head-rule"></div>
  <div class="summary">
    <div class="pair"><strong>{html.escape(d['labels'][0])}</strong><p>{hl_html(d['summary'][0])}</p></div>
    <div class="pair"><strong>{html.escape(d['labels'][1])}</strong><p>{hl_html(d['summary'][1])}</p></div>
  </div>
  <div class="b2-top">
    <section class="frame b2-c1">
      <h2>{html.escape(d['top_cards'][0]['title'])}</h2>
      <ul class="b2-ul">{c1_lis}</ul>
    </section>
    <div class="big-arr">→</div>
    <section class="frame b2-c2">
      <h2>{html.escape(d['top_cards'][1]['title'])}</h2>
      <div class="stages-row">{''.join(stage_cards)}</div>
    </section>
  </div>
  <div class="b2-bot">
    <section class="frame" style="flex:1.05">
      <h2>{html.escape(d['bottom_cards'][0]['title'])}</h2>
      <div class="mini-stack">{b0_items}</div>
    </section>
    <section class="frame" style="flex:1.07">
      <h2>{html.escape(d['bottom_cards'][1]['title'])}</h2>
      <div class="mini-stack">{b1_items}</div>
    </section>
    <section class="frame" style="flex:0.96">
      <h2>{html.escape(d['bottom_cards'][2]['title'])}</h2>
      <div class="mini-stack">{b2_checks}</div>
    </section>
  </div>
  <div class="footer"><span>Backup 02 &nbsp;&nbsp;&nbsp; Huawei Confidential</span>{f'<img src="{logo_uri}" alt="Huawei"/>' if logo_uri else ''}</div>
</div>"""


def render_html_and_pdf() -> tuple[pathlib.Path, pathlib.Path]:
    logo_uri = HW_LOGO.as_uri() if HW_LOGO.exists() else ""
    html_text = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"/>
<title>附录：完整正交构造因子矩阵与单用户真实构造样例</title>
<style>
@page {{ size: 1280px 720px; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; background: #fff; font-family: "Microsoft YaHei", "PingFang SC", sans-serif; color: #111; }}
.slide {{ position: relative; width: 1280px; height: 720px; padding: 24px 36px 40px; background: #fff; overflow: hidden; page-break-after: always; }}
.slide:last-child {{ page-break-after: auto; }}
.eyebrow {{ position: absolute; top: 8px; right: 36px; font-size: 11.5px; color: #666; }}
h1 {{ margin: 4px 0 0; font-size: 23.2px; line-height: 1.25; color: #C00000; font-weight: 700; }}
.head-rule {{ height: 2.5px; background: #C00000; margin-top: 8px; }}
.summary {{ display: flex; gap: 16px; margin-top: 10px; }}
.pair {{ flex: 1; display: flex; background: #F4F5F7; min-height: 68px; align-items: stretch; }}
.pair strong {{ width: 38px; background: #C00000; color: #fff; font-size: 15px; display: flex; align-items: center; justify-content: center; writing-mode: vertical-rl; letter-spacing: 3px; flex-shrink: 0; }}
.pair p {{ margin: 6px 10px; font-size: 13px; line-height: 1.38; color: #111; }}
.cols {{ display: flex; gap: 13px; margin-top: 18px; height: 504px; }}
.frame {{ position: relative; border: 1.2px solid #111; padding: 15px 9px 7px; display: flex; flex-direction: column; justify-content: space-between; background: #fff; }}
.frame h2 {{ position: absolute; top: -13px; left: 10px; margin: 0; padding: 0 6px; background: #fff; font-size: 14.2px; line-height: 24px; color: #C00000; font-weight: 700; }}
.hl {{ color: #C00000; font-weight: 700; }}
.footer {{ position: absolute; left: 36px; right: 36px; bottom: 10px; display: flex; justify-content: space-between; align-items: center; font-size: 11.5px; color: #666; }}
.footer img {{ height: 24px; }}
/* Backup 1 clean factor card matrix */
.mbody {{ display: flex; flex-direction: column; justify-content: flex-start; flex: 1; gap: 5px; }}
.mgrp {{ display: flex; flex-direction: column; gap: 2.5px; }}
.mgrp-h {{ background: #F2F2F2; color: #111; font-size: 11px; font-weight: 700; padding: 1.5px 7px; border-left: 3px solid #111; }}
.mgrid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 2.5px 5px; }}
.fcard {{ display: flex; align-items: center; border: 0.9px solid #111; border-left: 3.2px solid #111; border-radius: 3px; padding: 1.5px 6px; background: #fff; min-height: 20.5px; font-size: 10.6px; font-weight: 600; color: #111; line-height: 1.15; }}
.fcard.key {{ border-left-color: #C00000; color: #C00000; font-weight: 700; }}
.mgrid.p0 .fcard {{ min-height: 23px; }}
.mgrid.p1 .fcard {{ min-height: 20.5px; }}
.mgrid.p2 .fcard {{ min-height: 20.5px; }}
/* Backup 2 zero-table visual cards */
.b2-top {{ display: flex; align-items: center; gap: 6px; margin-top: 16px; height: 194px; }}
.b2-c1 {{ flex: 0 0 388px; height: 100%; }}
.b2-c2 {{ flex: 1; height: 100%; }}
.big-arr {{ font-size: 22px; font-weight: 700; color: #111; flex-shrink: 0; }}
.b2-ul {{ margin: 1px 0 0; padding-left: 12px; font-size: 11.8px; line-height: 1.4; list-style: none; }}
.b2-ul li {{ margin-bottom: 2.5px; text-indent: -9px; }}
.stages-row {{ display: flex; align-items: stretch; gap: 6px; flex: 1; padding-top: 3px; }}
.stage-box {{ flex: 1; border: 1.1px solid #111; border-radius: 5px; display: flex; flex-direction: column; overflow: hidden; background: #fff; }}
.st-hdr {{ background: #F2F2F2; border-bottom: 1px solid #111; padding: 4px 4px; text-align: center; font-size: 12px; font-weight: 700; color: #111; }}
.st-hdr.red {{ color: #C00000; }}
.stage-box p {{ margin: 6px 6px; font-size: 11.4px; line-height: 1.38; color: #111; }}
.stage-arr {{ display: flex; align-items: center; font-size: 15px; font-weight: 700; color: #111; flex-shrink: 0; }}
.b2-bot {{ display: flex; gap: 14px; margin-top: 16px; height: 292px; }}
.mini-stack {{ display: flex; flex-direction: column; gap: 5.5px; flex: 1; padding-top: 2px; }}
.mini-card {{ flex: 1; border: 1px solid #111; border-left: 4px solid #111; border-radius: 4px; padding: 4px 8px; display: flex; flex-direction: column; justify-content: center; background: #fff; }}
.mini-card.gray {{ background: #F8F9FA; }}
.mini-card.red-left {{ border-left-color: #C00000; }}
.mc-tag {{ font-size: 11.6px; font-weight: 700; color: #111; margin-bottom: 1.5px; }}
.mc-tag.red {{ color: #C00000; }}
.mc-desc {{ font-size: 11px; line-height: 1.33; color: #222; word-break: normal; overflow-wrap: anywhere; }}
</style></head><body>{_backup1_html(logo_uri)}{_backup2_html(logo_uri)}</body></html>"""

    html_p = OUT / "附录_正交因子明细与真实样例_2页backup.html"
    pdf_p = OUT / "附录_正交因子明细与真实样例_2页backup.pdf"
    html_p.write_text(html_text, encoding="utf-8")

    edge = pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    if not edge.exists():
        edge = pathlib.Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")
    subprocess.run(
        [str(edge), "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf_p}", html_p.as_uri()],
        check=True,
    )
    logger.info("Rendered 2-page Backup HTML & PDF -> %s (%d bytes)", pdf_p.name, pdf_p.stat().st_size)
    return html_p, pdf_p


def main() -> None:
    _, pdf_p = render_html_and_pdf()

    deck = DeckBuilder(TEMPLATE_PPTX)
    render_backup_pptx(deck.new_slide(bg_color="FFFFFF"))
    render_backup2_pptx(deck.new_slide(bg_color="FFFFFF"))
    deck.finalize_footers = lambda: None  # type: ignore[method-assign]
    out_pptx = OUT / "附录_正交因子明细与真实样例_2页backup.pptx"
    try:
        deck.save(out_pptx)
        logger.info("Saved 2-page editable Backup PPTX -> %s (%d bytes)", out_pptx.name, out_pptx.stat().st_size)
    except (PermissionError, OSError):
        alt = OUT / "附录_正交因子明细与真实样例_2页backup_v2.pptx"
        deck.save(alt)
        logger.warning("%s locked; saved -> %s", out_pptx.name, alt.name)

    doc = fitz.open(pdf_p)
    for i, page in enumerate(doc):
        blocks = [b for b in page.get_text("blocks") if b[1] < 512]
        max_y = max((b[3] for b in blocks), default=0)
        logger.info("Backup P%d bounds: rect=%s, max_content_y=%.1f (limit ~506)", i + 1, page.rect, max_y)
        page.get_pixmap(dpi=180).save(OUT / f"preview_b{i + 1}.png")
    doc.close()


if __name__ == "__main__":
    main()
