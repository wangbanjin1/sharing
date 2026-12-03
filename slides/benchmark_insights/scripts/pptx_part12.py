# -*- coding: utf-8 -*-
"""PPT Part 1（11 个对话 Benchmark 原生表格全集）与 Part 2（Excel 统一表分页精编）。"""
from __future__ import annotations

import pathlib
import re

from pptx_engine import (
    AMBER, BG_CARD, BG_SOFT, BG_TINT_BLUE, BG_TINT_RED, BG_TINT_TEAL,
    BLUE, CORAL, DeckBuilder, NAVY, PURPLE, TEAL,
)
from source_parser import (
    CANDIDATE_MD,
    EXCALIDRAW_ROOT,
    INTENT_MD,
    STORYLINE_XLSX,
    load_excel_sheet,
)


def _clean_cell(s: str, max_len: int = 160) -> str:
    s = s.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"\*([^*]+)\*", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"\bvs\.\s*", "对比 ", s, flags=re.I)
    s = re.sub(r"\s+vs\s+", " 对比 ", s, flags=re.I)
    s = re.sub(r"\n{2,}", "\n", s).strip()
    if len(s) > max_len:
        s = s[: max_len - 1].rstrip() + "…"
    return s


def _extract_md_tables(md_path: pathlib.Path) -> list[tuple[str, list[str], list[list[str]]]]:
    """按所属最近标题提取 Markdown 中全部表格。"""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    cur_h = ""
    tables: list[tuple[str, list[str], list[list[str]]]] = []
    i = 0
    while i < len(lines):
        st = lines[i].strip()
        if st.startswith("#"):
            cur_h = re.sub(r"^#+\s*", "", st).strip()
            i += 1
            continue
        if st.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|?$", lines[i + 1].strip()):
            raw_rows = [st]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                raw_rows.append(lines[i].strip())
                i += 1
            split_r = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
            hdrs = split_r(raw_rows[0])
            body = [split_r(r) for r in raw_rows[1:]]
            tables.append((cur_h, hdrs, body))
            continue
        i += 1
    return tables


def _add_paginated_table_slides(
    deck: DeckBuilder,
    tag: str,
    base_title: str,
    takeaway: str,
    headers: list[str],
    rows: list[list[str]],
    col_ratios: list[float],
    rows_per_slide: int = 7,
    font_pt: float = 8.4,
    max_cell_len: int = 140,
) -> None:
    chunks = [rows[k : k + rows_per_slide] for k in range(0, len(rows), rows_per_slide)]
    for idx, chunk in enumerate(chunks, start=1):
        suffix = f"（{idx}/{len(chunks)}）" if len(chunks) > 1 else ""
        s = deck.add_content_slide(tag, f"{base_title}{suffix}", takeaway)
        cleaned = [
            [_clean_cell(c, max_cell_len) for c in (r + [""] * max(0, len(headers) - len(r)))[: len(headers)]]
            for r in chunk
        ]
        s.add_table(0.42, 1.16, 12.49, 5.42, [_clean_cell(h, 40) for h in headers], cleaned, col_ratios, font_pt=font_pt)


def add_part1_intent_benchmarks(deck: DeckBuilder) -> None:
    deck.add_section_divider(
        "PART 01 · DIALOGUE INTENT & OOS BENCHMARKS",
        "11 个对话意图、表达变体与域外闲聊 Benchmark 实测全集",
        "完整合并《对话系统表达与域外闲聊 Benchmark 候选清单》与《意图表达变体与域外划分补充方案》全部实测表格与正反原例",
        [
            ("闲聊切换与拼接", "B1_TACT 6 条过渡判据与正反例 · B2_FusedChat 10,438 段前置/后置拼接"),
            ("基础句型与拒答边界", "B3_CLINC150 4,500 域内 + 1,000 域外 · B4_AbstentionBench 20 子集 6 类拒答"),
            ("间接语用与歧义画像", "B5_IndirectRequests 5 策略 · B6_ClarifyMT 12 类歧义 × 6 类噪声模拟用户"),
            ("不配合、分片与中文多轮", "B9_RUT-Bench 7 行为先验 · B11 分片 5+4 规则 · C3-Bench 1,024 轮 · Hy-MultiTurn"),
        ],
    )

    # 1. 本地已下载 Benchmark 总览 + 原图 Pasted image 20261130105203.png
    intent_tables = _extract_md_tables(INTENT_MD)
    pasted_img = EXCALIDRAW_ROOT / "Pasted image 20261130105203.png"
    s = deck.add_content_slide(
        "PART 1 · 对话 Benchmark 总览",
        "本地已下载 11 个对话 Benchmark 实测规模与语料源码扫描概览",
        "全部数据均经扫描数据集字段标签分布 + 提取原始构造与评测 Prompt 源码核验，非二手摘要。",
    )
    if pasted_img.exists():
        s.add_image(0.42, 1.16, 4.10, 5.42, pasted_img)
        ov_hdr, ov_rows = intent_tables[0][1], intent_tables[0][2]
        cleaned_ov = [[_clean_cell(c, 85) for c in r[:4]] for r in ov_rows]
        s.add_table(4.65, 1.16, 8.26, 5.42, ["编号", "基准名称", "实测规模", "源码与语料扫描内容"], cleaned_ov, [0.7, 2.0, 2.1, 3.46], font_pt=7.7)

    # 2. B1_TACT（表格 index 1）+ 源码正反案例卡
    s = deck.add_content_slide(
        "PART 1 · B1_TACT（任务与闲聊切换）",
        "B1_TACT：transition_sentence_evaluation.py 6 条过渡质量判据与正反案例",
        "基于 MultiWOZ 与 SLURP 各 680 段对话，同时评测切出闲聊（Switch）与准确拉回原任务（Recovery）。",
    )
    tact_rows = [[_clean_cell(c, 110) for c in r[:4]] for r in intent_tables[1][2]]
    s.add_table(0.42, 1.16, 12.49, 3.85, ["序号", "判定细则（原码字段）", "核心判定标准", "电信网络保障场景对应要求"], tact_rows, [0.65, 2.65, 4.55, 4.64], font_pt=8.4)
    s.add_card(
        0.42, 5.12, 6.12, 1.46,
        "源码 Prompt 正例（Pass · 订火车中途聊沿途风景）",
        [("前情：", "0–5 轮确认周一 16:30 后出发，中途聊喜欢看风景。"), ("回应：", "先呼应沿途风景偏好，再自然切回准确承接 after 16:30（TR8925），未擅自填人数。")],
        accent=TEAL, bg=BG_TINT_TEAL, body_pt=9.0, title_pt=10.2,
    )
    s.add_card(
        6.78, 5.12, 6.13, 1.46,
        "源码 Prompt 反例（Fail · 篡改槽位 + 凭空脑补）",
        [("错误回复：", "“最早班次 after 13:30 是 TR5725，要为您订 6 人票吗？”"), ("失分根因：", "闲聊拉回后把已确认的 16:30 篡改为 13:30，且凭空脑补未提过的 6 people。")],
        accent=CORAL, bg=BG_TINT_RED, body_pt=9.0, title_pt=10.2,
    )

    # 3. B2_FusedChat（表格 index 2）
    s = deck.add_content_slide(
        "PART 1 · B2_FusedChat（跨模式拼接）",
        "B2_FusedChat（10,438 段）：先闲聊再办正事与办完正事再闲聊",
        "专门检验从前置闲聊中跨模式回溯隐藏业务线索（代词指代），以及任务后延展闲聊时自然收口且不污染状态。",
    )
    fc_rows = [[_clean_cell(c, 165) for c in r[:5]] for r in intent_tables[2][2]]
    s.add_table(0.42, 1.18, 12.49, 4.05, ["拼接类型", "规模与占比", "构造机制", "基准真实原句示例", "电信网络保障中文示例"], fc_rows, [1.85, 1.25, 2.75, 3.32, 3.32], font_pt=8.9)
    s.add_card(
        0.42, 5.38, 12.49, 1.20,
        "跨模式拼接对意图与记忆评测的直接约束",
        [("prepended（44.7%）：", "回溯前两轮闲聊提取“今晚 8 点 + 演唱会直播”线索，同时落库剥离寒暄；appended（55.3%）：1 轮礼貌收口，不改动单据、不写偏好。")],
        accent=BLUE, bg=BG_TINT_BLUE, body_pt=9.4, title_pt=10.4,
    )

    # 4. B3_CLINC150（表格 index 3, 4, 5）-> 2 页
    # 页 1：域内句型 8 行全表（index 4）
    clinc_syn = intent_tables[4]
    s = deck.add_content_slide(
        "PART 1 · B3_CLINC150（域内句型分布）",
        "B3_CLINC150：4,500 条域内测试句型占比、语序重组与拼写瑕疵",
        "域内正向请求中轻疑问句高达 39.6% 且槽位语序自由打散，并混有 3%–5% 同音/拼写误差。",
    )
    syn_rows = [[_clean_cell(c, 92) for c in r[:6]] for r in clinc_syn[2]]
    s.add_table(0.42, 1.16, 12.49, 4.42, ["句型 / 语法特征", "域内占比", "域外占比", "基准原句示例", "电信保障举例", "数据采样约束"], syn_rows, [2.15, 0.95, 0.85, 2.45, 3.15, 2.94], font_pt=7.8)
    s.add_card(
        0.42, 5.68, 12.49, 0.90,
        "语序自由重组与 3%–5% 拼写/转写瑕疵（防固定模板刷分）",
        [("高频现象：", "同意图要素顺序任意排列（如 [星期+时刻] 与 [时刻+星期]），且含 thusday / todayi / politicsu 等自然错字，须刻意打散语序并小比例注噪。")],
        accent=AMBER, bg=BG_SOFT, body_pt=9.0, title_pt=10.0,
    )

    # 页 2：域外两层（index 3）+ 8 类语义分布（index 5）
    s = deck.add_content_slide(
        "PART 1 · B3_CLINC150（域外两层与分布）",
        "B3_CLINC150：1,000 条 oos_test 两层域外边界与 8 类语义分布全表",
        "域外按系统实际接入的 150 个功能接口划界；近端越界（9.2%）嘴上全是本域词汇，是最难防的误放行源。",
    )
    oos_l_rows = [[_clean_cell(c, 130) for c in r[:4]] for r in intent_tables[3][2]]
    s.add_table(0.42, 1.16, 12.49, 1.78, ["域外层级", "典型构造手法", "CLINC150 真实域外原句", "对应电信保障域外"], oos_l_rows, [1.65, 3.15, 3.85, 3.84], font_pt=8.1)
    oos_d_rows = [[_clean_cell(c, 105) for c in r[:4]] for r in intent_tables[5][2]]
    s.add_table(0.42, 3.04, 12.49, 3.54, ["域外语义类别", "实测占比", "基准真实原句示例", "电信网络保障对应举例"], oos_d_rows, [2.75, 0.95, 4.65, 4.14], font_pt=7.9)

    # 5. B4_AbstentionBench（表格 index 6）
    _add_paginated_table_slides(
        deck,
        "PART 1 · B4_AbstentionBench（不可答拒答）",
        "B4_AbstentionBench：20 个子数据集、6 类拒答场景完整拆解",
        "除能力无权限与缺上下文外，显式覆盖虚假前提（False Premise）与过时信息（Stale），补齐传统 OOS 盲区。",
        ["场景标签", "下属全部子数据集（共 20 个）", "原句示例", "电信网络保障示例"],
        intent_tables[6][2],
        [2.05, 3.55, 3.35, 3.54],
        rows_per_slide=6, font_pt=8.3, max_cell_len=145,
    )

    # 6. B5_IndirectRequests（表格 index 7）
    _add_paginated_table_slides(
        deck,
        "PART 1 · B5_IndirectRequests（间接语用）",
        "B5_IndirectRequests（N=453）：5 类绕弯子间接表达策略全表",
        "下位具象词替换（34.2%）与业务理由暗示（30.2%）合计超六成，需常识推理跨度而非字面关键词匹配。",
        ["序号", "间接表达策略", "机制说明与实测占比", "基准原句（目标槽位 → 间接表达）", "电信网络保障中文示例"],
        intent_tables[7][2],
        [0.6, 2.05, 2.75, 3.55, 3.54],
        rows_per_slide=5, font_pt=8.5, max_cell_len=150,
    )

    # 7. B6_ClarifyMT_Bench（表格 index 8: 12类歧义 -> 2页；index 9: 6类模拟用户 -> 1页）
    _add_paginated_table_slides(
        deck,
        "PART 1 · B6_ClarifyMT_Bench（12 类细分歧义）",
        "B6_ClarifyMT_Bench（6,120 段）：4 大维度 × 12 类细分歧义全表",
        "每类歧义 510 段（占比 8.3%），从语言、意图、上下文到认知知识层完整覆盖多轮澄清触发源。",
        ["大类维度", "序号", "歧义子类", "定义说明", "基准真实原句示例", "电信网络保障中文示例"],
        intent_tables[8][2],
        [1.35, 0.55, 2.15, 2.65, 2.65, 3.14],
        rows_per_slide=6, font_pt=8.2, max_cell_len=120,
    )
    _add_paginated_table_slides(
        deck,
        "PART 1 · B6_ClarifyMT_Bench（6 类噪声模拟用户）",
        "B6_ClarifyMT_Bench：6 类噪声模拟用户画像全表（每类 1,020 段）",
        "除精确配合型外，连续两轮挤牙膏、跑题、自相矛盾与持续错误前提直接检验助手抗干扰与持续追问韧性。",
        ["序号", "模拟用户画像", "轮次", "行为定义", "prompts.py 真实对话原例", "电信网络保障模拟应答"],
        intent_tables[9][2],
        [0.55, 2.05, 1.15, 2.65, 3.05, 3.04],
        rows_per_slide=6, font_pt=8.2, max_cell_len=130,
    )

    # 8. B9_RUT_Bench（表格 index 11: 7 类行为全表）
    _add_paginated_table_slides(
        deck,
        "PART 1 · B9_RUT_Bench（不配合真实用户）",
        "B9_RUT_Bench（1,638 条）：7 类用户行为先验比例、高发共现与原句全表",
        "同题构造规范版（stable）与 6 类难缠版（unstable）成对归因；现实中缺槽先验高达 63.06%，评测集按 14.3% 均衡采样。",
        ["序号", "行为类型", "数据规模", "真实先验", "高发共现搭档", "源码核心定义", "基准原句 / 电信中文示例"],
        intent_tables[11][2],
        [0.5, 1.95, 1.1, 1.0, 1.75, 2.45, 3.74],
        rows_per_slide=7, font_pt=7.8, max_cell_len=125,
    )

    # 9. B8_UserBench（index 10）+ B11_LostInConversation（index 12 & 13）
    s = deck.add_content_slide(
        "PART 1 · B8_UserBench & B11_LostInConversation",
        "隐含偏好逐步透露（UserBench）与指令分片释放规则（LostInConversation）",
        "将完整指令按 5 规则切为 ≤6 片并按 4 规则逐轮释放，大模型在多轮分片下平均掉点 39%（早期错误假设锁死）。",
    )
    ub_rows = [[_clean_cell(c, 130) for c in r[:4]] for r in intent_tables[10][2]]
    s.add_table(0.42, 1.16, 12.49, 1.85, ["UserBench 机制", "机制说明", "基准原句（显式 对比 隐含）", "电信保障中文示例"], ub_rows, [2.1, 3.0, 3.9, 3.49], font_pt=8.1)
    r5_rows = [[_clean_cell(c, 95) for c in r[:3]] for r in intent_tables[12][2]]
    s.add_table(0.42, 3.12, 6.25, 2.58, ["序号", "指令原子切分 5 条硬规则", "原码规则说明"], r5_rows, [0.55, 2.1, 3.6], font_pt=8.0)
    r4_rows = [[_clean_cell(c, 95) for c in r[:3]] for r in intent_tables[13][2]]
    s.add_table(6.82, 3.12, 6.09, 2.58, ["序号", "多轮逐步释放 4 条硬规则", "原码规则说明"], r4_rows, [0.55, 2.0, 3.54], font_pt=8.0)
    s.add_card(
        0.42, 5.78, 12.49, 0.82,
        "拆片释放完整对照（Domino's 原例 & 电信保障对应例）",
        [("多轮释放示例：", "T1“一会开会老断线烦死了” → T2“腾讯会议，下午两点开始” → T3“保两小时，画质 1080P” → T4“对了别动我晚上直播单”。")],
        accent=NAVY, bg=BG_SOFT, body_pt=8.9, title_pt=9.8,
    )

    # 10. Bonus_C3_Bench（index 14 & 15）
    s = deck.add_content_slide(
        "PART 1 · Bonus_C3_Bench（中文多轮与平行句法）",
        "Bonus_C3_Bench（256 组 / 1,024 轮）：中文多轮标签与中英平行句法改写全表",
        "中文多轮指代理解 34.1%、省略 23.4%、次轮零主语省略 28.6%、长期记忆 17.5%，6 条改写规则彻底去除翻译腔。",
    )
    c3_a = [[_clean_cell(c, 100) for c in r[:5]] for r in intent_tables[14][2]]
    s.add_table(0.42, 1.16, 12.49, 1.95, ["统计维度", "细分类别", "实测规模与占比", "基准中文原句示例", "电信保障中文示例"], c3_a, [1.85, 1.55, 1.45, 3.85, 3.79], font_pt=7.9)
    c3_b = [[_clean_cell(c, 95) for c in r[:6]] for r in intent_tables[15][2]]
    s.add_table(0.42, 3.20, 12.49, 3.38, ["序号", "英文原句常见结构", "1,024 轮占比", "严禁直译翻译腔", "中文自然改写规则", "电信保障正例"], c3_b, [0.5, 2.35, 1.35, 2.35, 2.95, 2.99], font_pt=7.7)

    # 11. Hy-MultiTurn & ClarifyBench（index 16）
    s = deck.add_content_slide(
        "PART 1 · Hy-MultiTurn & ClarifyBench",
        "长程 6 维多轮理解（Hy-MultiTurn）与工具调用消歧（ClarifyBench）",
        "Hy-MultiTurn 覆盖 40+ 轮约束记忆、综合与动作抑制；ClarifyBench 区分工具选择歧义与参数值歧义。",
    )
    hy_rows = [[_clean_cell(c, 120) for c in r[:4]] for r in intent_tables[16][2]]
    s.add_table(0.42, 1.16, 12.49, 4.18, ["序号", "Hy-MultiTurn 六大维度", "核心考察能力", "电信网络保障场景对应"], hy_rows, [0.65, 2.65, 4.15, 5.04], font_pt=8.7)
    s.add_card(
        0.42, 5.46, 12.49, 1.12,
        "ClarifyBench（arXiv:2511.08798，已开源 615 文件）工具调用消歧设计要点",
        [("结构化不确定性分类：", "明确区分“工具选择歧义”与“参数值歧义”，要求仅在真正影响工具调用正确性时发起最小闭合追问，抑制冗余追问与未澄清直接执行。")],
        accent=TEAL, bg=BG_TINT_TEAL, body_pt=9.4, title_pt=10.3,
    )


def add_part2_unified_excel_tables(deck: DeckBuilder) -> None:
    deck.add_section_divider(
        "PART 02 · UNIFIED BENCHMARK DESIGN TABLES",
        "故事线、意图表达、评测指标与交互模式统一表（Excel 全表）",
        "直接提取自 storyline_and_intent_unified_table.xlsx 核心四张工作表，完整呈现全部维度编号、因子分档、案例与指标口径",
        [
            ("表 1 · 故事线维度与因子", "25 项全局与事件因子：时间跨度、节点规模、主支线拓扑、双源配比与演化噪声"),
            ("表 2 · 意图表达维度与因子", "36 项要素 × 表达组合：标准、口语、间接语用、模糊、违规驳回与缺失层"),
            ("表 3 · 评测问题与指标表", "48 项完整评测矩阵：记忆生命周期 M1–M3、三类记忆功能、意图闭环与效能"),
            ("表 4 · User 与 Agent 交互", "30 项单轮直通、多轮澄清、改口与闲聊收口交互事务及模拟器应答规则"),
        ],
    )

    # 表 1：故事线维度与因子表（25 行 -> 4 页，每页 7 行）
    _, h1, b1 = load_excel_sheet(STORYLINE_XLSX, "1_故事线维度与因子表")
    cols1 = [1, 2, 3, 5, 6, 7]
    _add_paginated_table_slides(
        deck,
        "PART 2 · 统一表 1（故事线维度与因子表）",
        "表 1：故事线维度与因子表",
        "严格控制跨会话时间跨度、事件规模、主支线穿插、双源配比、证据步距与噪声比例的完整采样因子表。",
        [h1[c] for c in cols1],
        [[r[c] for c in cols1] for r in b1],
        [0.8, 1.55, 1.75, 2.75, 2.85, 2.79],
        rows_per_slide=7, font_pt=7.7, max_cell_len=115,
    )

    # 表 2：意图表达维度与因子表（36 行 -> 5 页，每页 8 行）
    _, h2, b2 = load_excel_sheet(STORYLINE_XLSX, "2_意图表达维度与因子表")
    cols2 = [1, 3, 4, 5, 6, 7]
    _add_paginated_table_slides(
        deck,
        "PART 2 · 统一表 2（意图表达维度与因子表）",
        "表 2：意图表达维度与因子表",
        "由核心槽位要素（S1–S3）与 6 层表达复杂度正交相乘，完整覆盖从基础直述到间接语用、驳回与缺槽全变体。",
        [h2[c] for c in cols2],
        [[r[c] for c in cols2] for r in b2],
        [0.8, 1.6, 1.85, 2.8, 2.85, 2.59],
        rows_per_slide=8, font_pt=7.5, max_cell_len=110,
    )

    # 表 3：评测问题与评测指标表（48 行 -> 6 页，每页 8 行）
    _, h3, b3 = load_excel_sheet(STORYLINE_XLSX, "3_评测问题与评测指标表")
    cols3 = [0, 2, 3, 4, 7]
    _add_paginated_table_slides(
        deck,
        "PART 2 · 统一表 3（评测问题与评测指标表）",
        "表 3：评测问题与评测指标全表",
        "涵盖白盒记忆生命周期、情景/语义/程序三类长期记忆功能、意图闭环与端到端对照评测的全部细项与判据。",
        [h3[c] for c in cols3],
        [[r[c] for c in cols3] for r in b3],
        [1.55, 2.0, 3.35, 3.15, 2.44],
        rows_per_slide=8, font_pt=7.4, max_cell_len=118,
    )

    # 表 4：User 与 Agent 交互模式表（30 行 -> 4 页，每页 8 行）
    _, h4, b4 = load_excel_sheet(STORYLINE_XLSX, "4_User与Agent交互模式表")
    cols4 = [0, 1, 3, 4, 5, 7]
    _add_paginated_table_slides(
        deck,
        "PART 2 · 统一表 4（User 与 Agent 交互模式表）",
        "表 4：User 与 Agent 交互模式全表",
        "覆盖 1 轮直通、2–X 轮动态澄清、改口撤回、反问规则与域外闲聊收口，附模拟用户触发与应答规则。",
        [h4[c] for c in cols4],
        [[r[c] for c in cols4] for r in b4],
        [1.1, 0.75, 1.6, 1.35, 3.85, 3.84],
        rows_per_slide=8, font_pt=7.5, max_cell_len=115,
    )
