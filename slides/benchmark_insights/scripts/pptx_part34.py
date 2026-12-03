# -*- coding: utf-8 -*-
"""PPT Part 3（长期记忆论文矩阵 + 11 份记忆 Excalidraw 原图与笔记）与 Part 4（4 份混合/自进化 Excalidraw）。"""
from __future__ import annotations

import pathlib
import re

from pptx_engine import (
    AMBER, BG_CARD, BG_SOFT, BG_TINT_AMBER, BG_TINT_BLUE, BG_TINT_RED, BG_TINT_TEAL,
    BLUE, CORAL, DeckBuilder, NAVY, PURPLE, SLATE, TEAL,
)
from source_parser import (
    MEMORY_MATRIX_MD,
    ExcalidrawNote,
    load_all_excalidraw_notes,
)


def _trim(s: str, max_len: int = 210) -> str:
    s = re.sub(r"\s*\n\s*", "\n", s.strip())
    if len(s) > max_len:
        return s[: max_len - 1].rstrip() + "…"
    return s


def _bullet_lines(text: str, max_items: int = 5, max_chars_each: int = 135) -> list[str]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    out = []
    for ln in lines:
        ln = re.sub(r"^(•|-|\*)\s*", "", ln)
        if len(ln) > max_chars_each:
            ln = ln[: max_chars_each - 1].rstrip() + "…"
        out.append(ln)
        if len(out) >= max_items:
            break
    return out


def _add_excalidraw_note_slides(deck: DeckBuilder, note: ExcalidrawNote, part_tag: str) -> None:
    """将单份 Excalidraw 笔记无损铺开为 2–3 页高清 PPT（原论文大图 + 公式卡 + 全生命周期与实证）。"""
    short_title = note.title.split("·")[0].strip()

    # ── 页 A：徽章 + 原论文高清大图（前 1–2 张）+ 公式卡（如有）──
    takeaway_a = _trim(note.subtitle, 108)
    s1 = deck.add_content_slide(part_tag, note.title[:48], takeaway_a)

    # 顶部 3 个徽章
    if note.badges:
        bw = (12.49 - 0.28) / 3.0
        colors = [NAVY, BLUE, TEAL]
        for idx, (bt, bd) in enumerate(note.badges[:3]):
            bx = 0.42 + idx * (bw + 0.14)
            s1.add_rect(bx, 1.14, bw, 0.62, fill=BG_CARD, line_color="CBD5E1", line_pt=0.7, rounded=True)
            s1.add_rect(bx, 1.14, 0.06, 0.62, fill=colors[idx % 3])
            s1.add_textbox(bx + 0.12, 1.16, bw - 0.18, 0.58, [
                {"runs": [(_trim(bt, 28), 9.6, True, colors[idx % 3])], "spc_aft": 1.0, "line_spc": 108000},
                {"runs": [(_trim(bd, 36), 8.5, False, SLATE)], "spc_aft": 0.0, "line_spc": 108000},
            ], pad=(0.02, 0.02, 0.02, 0.02))

    y_img_top = 1.84 if note.badges else 1.16
    has_eq = bool(note.eq_images)
    eq_h = 0.96 if has_eq else 0.0
    fig_avail_h = 6.56 - y_img_top - eq_h - (0.10 if has_eq else 0.0)

    primary_figs = note.figures[:2]
    extra_figs = note.figures[2:]

    if len(primary_figs) == 1:
        fp, ct, cd = primary_figs[0]
        s1.add_image(0.42, y_img_top, 12.49, fig_avail_h - 0.34, fp)
        s1.add_textbox(0.42, y_img_top + fig_avail_h - 0.32, 12.49, 0.30, [
            {"runs": [(_trim(f"{ct}：{cd}", 112), 8.3, False, SLATE)], "align": "ctr", "spc_aft": 0.0}
        ], anchor="ctr")
    elif len(primary_figs) == 2:
        # 2 张原图左右并排，均保持原纵横比高清呈现
        for idx, (fp, ct, cd) in enumerate(primary_figs):
            fx = 0.42 + idx * 6.32
            s1.add_image(fx, y_img_top, 6.16, fig_avail_h - 0.42, fp)
            s1.add_textbox(fx, y_img_top + fig_avail_h - 0.40, 6.16, 0.38, [
                {"runs": [(_trim(ct, 52), 8.2, True, NAVY)], "align": "ctr", "spc_aft": 0.0}
            ], anchor="ctr")

    if has_eq:
        s1.add_image(0.42, 6.56 - eq_h, 12.49, eq_h, note.eq_images[0])

    # ── 若有第 3 张高清原图（如 BRIDGE fig3 / Graph_vs_Vector fig2），单独专页高清展示 ──
    if extra_figs:
        fp3, ct3, cd3 = extra_figs[0]
        s_ex = deck.add_content_slide(
            part_tag,
            f"{short_title} · 关键实测图与核心对比",
            _trim(cd3 or ct3, 108),
        )
        s_ex.add_image(0.42, 1.18, 12.49, 3.92, fp3)
        if note.core_sections:
            rows = [[_trim(t, 36), _trim(b, 170)] for t, b in note.core_sections[:3]]
            s_ex.add_table(0.42, 5.20, 12.49, 1.38, ["核心维度", "详细机制说明"], rows, [2.6, 9.89], font_pt=8.2)

    # ── 页 B：核心定位 + 全生命周期/评测流水线五阶段表 + 实证结论与启发 ──
    emp_takeaway = _trim((note.empirical_body or note.insight_body or note.subtitle).splitlines()[0], 108)
    s2 = deck.add_content_slide(
        part_tag,
        f"{short_title} · 机制拆解、全生命周期与实证结论",
        emp_takeaway,
    )

    # 上半区：五阶段流水线（或核心定位表）
    pipe_rows: list[list[str]] = []
    if note.pipelines:
        # 优先取最核心的主生命周期（若是多套，合并紧凑展示或取主表）
        if len(note.pipelines) == 1:
            for st, ss, sb in note.pipelines[0].steps[:5]:
                pipe_rows.append([_trim(f"{st}\n{ss}" if ss else st, 42), _trim(sb, 175)])
        else:
            for pg in note.pipelines:
                summary = "；".join(f"{st.split('（')[0]}:{_trim(ss or sb, 48)}" for st, ss, sb in pg.steps[:5])
                pipe_rows.append([_trim(pg.title.split("（")[0], 34), _trim(summary, 225)])

    if pipe_rows:
        tbl_h = 3.22 if (note.empirical_body or note.insight_body) else 5.38
        s2.add_table(
            0.42, 1.16, 12.49, tbl_h,
            ["阶段 / 记忆环节", "算法流程、阈值设定、触发时机与淘汰机制"],
            pipe_rows, [2.65, 9.84], font_pt=8.2,
        )
        y_bot = 1.16 + tbl_h + 0.14
    else:
        rows = [[_trim(t, 38), _trim(b, 185)] for t, b in note.core_sections[:4]]
        s2.add_table(0.42, 1.16, 12.49, 3.22, ["核心设计模块", "详细机制与参数"], rows, [2.8, 9.69], font_pt=8.3)
        y_bot = 4.52

    bot_h = 6.58 - y_bot
    if bot_h >= 1.2:
        if note.empirical_body and note.insight_body:
            s2.add_card(
                0.42, y_bot, 6.16, bot_h,
                _trim(note.empirical_title or "原论文核心实证结论", 38),
                _bullet_lines(note.empirical_body, max_items=4, max_chars_each=112),
                accent=TEAL, bg=BG_TINT_TEAL, body_pt=8.7, title_pt=10.2, spc_aft=3.0,
            )
            s2.add_card(
                6.74, y_bot, 6.17, bot_h,
                _trim(note.insight_title or "核心启发与落地建议", 38),
                _bullet_lines(note.insight_body, max_items=4, max_chars_each=112),
                accent=BLUE, bg=BG_TINT_BLUE, body_pt=8.7, title_pt=10.2, spc_aft=3.0,
            )
        elif note.empirical_body:
            s2.add_card(
                0.42, y_bot, 12.49, bot_h,
                _trim(note.empirical_title or "原论文示例与实证结论", 52),
                _bullet_lines(note.empirical_body, max_items=4, max_chars_each=220),
                accent=TEAL, bg=BG_TINT_TEAL, body_pt=9.0, title_pt=10.4, spc_aft=3.5,
            )
        elif note.core_sections:
            s2.add_card(
                0.42, y_bot, 12.49, bot_h,
                "核心定位与关键机制",
                [_trim(f"{t}：{b}", 210) for t, b in note.core_sections[:3]],
                accent=NAVY, bg=BG_SOFT, body_pt=8.8, title_pt=10.2, spc_aft=3.0,
            )

    # ── 若有特别重要的补充块（如 Evo-Memory 的 ExpRAG/ReMem 对比 + 时延权衡、BRIDGE 副作用与跨厂商裁判）单独加 1 页 ──
    if note.extra_sections and note.slug in ("11_BRIDGE_2026", "01_Evo_Memory_2025"):
        s3 = deck.add_content_slide(
            part_tag,
            f"{short_title} · 关键机制对比与工程边界补充",
            "保留 Excalidraw 笔记中的专项对比与边界反思，补齐实操落地细节。",
        )
        n_ex = min(2, len(note.extra_sections))
        if n_ex == 1:
            et, eb = note.extra_sections[0]
            s3.add_card(0.42, 1.18, 12.49, 5.36, et, _bullet_lines(eb, 7, 230), accent=AMBER, bg=BG_TINT_AMBER, body_pt=10.0, title_pt=11.8)
        else:
            for idx, (et, eb) in enumerate(note.extra_sections[:2]):
                s3.add_card(0.42 + idx * 6.32, 1.18, 6.16, 5.36, _trim(et, 36), _bullet_lines(eb, 6, 130), accent=BLUE if idx == 0 else AMBER, bg=BG_CARD, body_pt=9.4, title_pt=11.0)


def add_part3_memory_matrix_and_notes(deck: DeckBuilder) -> None:
    mem_notes, _ = load_all_excalidraw_notes()

    deck.add_section_divider(
        "PART 02 · LONG-TERM MEMORY MATRIX & EXCALIDRAW NOTES",
        "长期记忆代表论文矩阵与 11 份记忆 Excalidraw 笔记全集",
        "完整融入 26 张原论文高清架构图、LaTeX 公式卡、五阶段生命周期流水线与建图/向量严格复现实测数据",
        [
            ("认知底座与补充说明", "三类长期记忆认知心理学定义与当代智能体扩展补充"),
            ("语义与图谱记忆", "Mem0 / Mem0g · Zep / Graphiti · MIRIX 2.0 多元超图与原话子串核验"),
            ("程序经验与 RL 记忆", "ReasoningBank · REM 受阻门控 · Memp 淘汰 · Memory-R1 · AgeMem"),
            ("极简边界与建图实测", "BRIDGE 能力反转与置顶诊断 · Zep 与 Mem0 拓扑/检索/成本严格复现"),
        ],
    )

    # 1. 补充说明页（源自 long_term_memory_and_paper_matrix.md 底部补充说明）
    s = deck.add_content_slide(
        "PART 2 · 长期记忆矩阵总览",
        "三类长期记忆：认知心理学定义与当代智能体扩展补充",
        "情景记忆补齐双时态与完成状态，语义记忆补齐场景作用域与有效期，程序记忆补齐禁用边界与原话出处核验。",
    )
    s.add_table(
        0.42, 1.18, 12.49, 5.36,
        ["记忆类型", "认知心理学基础定义", "当代智能体系统新增的关键结构补充（源自论文矩阵补充说明）"],
        [
            [
                "情景记忆\n(Episodic)",
                "记录特定时间与情境下亲历的单次具体事件（发生了什么、何时发生），基础形式为“起因 → 经过 → 结果”。",
                "1. 增加发生时间与提及时间的分离记录，解决跨会话时间错位问题；\n2. 增加事件唯一行号标识，解决无日期重复事件被误合并问题；\n3. 增加事件完成状态标记，解决口头计划与实际已发生事件混淆问题。",
            ],
            [
                "语义记忆\n(Semantic)",
                "脱离单次具体事件的一般客观知识与稳定事实断言，基础形式为“主体 — 属性/关系 — 目标取值”三元组。",
                "1. 增加场景与时段条件作用域，解决同一用户跨场景同名偏好混淆问题；\n2. 增加生效与失效时间戳，解决偏好变更直接覆盖丢历史或新旧冲突问题；\n3. 增加来源事件关联列表，解决单次偶发提及与长期稳定习惯难区分问题。",
            ],
            [
                "程序记忆\n(Procedural)",
                "指导在特定条件下如何执行动作的程序性技能知识，基础形式为“触发条件 → 执行动作”产生式规则。",
                "1. 增加显式禁用边界，解决相似任务盲目套用旧经验导致效果下降问题；\n2. 增加失败根因与恢复步骤，解决只记成功做法、遇异常无法处理问题；\n3. 增加原话出处与执行结果校验，解决模型自评误判把错误经验写入库问题。",
            ],
        ],
        [1.75, 4.15, 6.59],
        font_pt=9.2,
    )

    # 2. 逐篇渲染全部 11 份记忆 Excalidraw 笔记
    for idx, note in enumerate(mem_notes, start=1):
        _add_excalidraw_note_slides(deck, note, f"PART 2 · 记忆笔记 ({idx:02d}/{len(mem_notes):02d})")


def add_part4_rsi_and_closing(deck: DeckBuilder) -> None:
    _, rsi_notes = load_all_excalidraw_notes()

    deck.add_section_divider(
        "PART 03 · HYBRID INTERACTION & SELF-EVOLVING BENCHMARKS",
        "4 份混合交互与自进化 Benchmark Excalidraw 笔记全集",
        "完整嵌入 Evo-Memory、EvoMemBench、Drift-Bench++ 与 PAST-Bench 全部 11 张原论文高清架构图、公式卡与实证结论",
        [
            ("Evo-Memory (2025)", "10 类任务流式化改造 · Search-Synthesis-Evolve · ExpRAG 与 ReMem 剪枝"),
            ("EvoMemBench (2026)", "回合内/跨回合 × 知识/执行四象限 · 15 种架构对比 3 大强长上下文基线"),
            ("Drift-Bench++ (2026)", "11 类沟通缺陷 × 5 类 GDMS 画像 · 隐式漂移 · GRIP 诊断与 1.6 万线上验证"),
            ("PAST-Bench (2026)", "26 族 204 回合严格跨会话清空 · 成对消融 Δ 与机制分 Mech · Hermes+ 协同"),
        ],
    )

    for idx, note in enumerate(rsi_notes, start=1):
        _add_excalidraw_note_slides(deck, note, f"PART 3 · 混合与自进化 ({idx:02d}/{len(rsi_notes):02d})")

    # 终页：完整素材归档地图
    s = deck.add_content_slide(
        "SUMMARY · 资料汇编地图",
        "全套公开意图、记忆与混合 Benchmark 原生资料索引汇总",
        "本 PPT 与同源带目录 A4 横向 PDF 完整收录全部公开 Benchmark 实测表、15 份 Excalidraw 笔记与 37 张高清原论文图。",
    )
    s.add_table(
        0.42, 1.18, 12.49, 5.36,
        ["模块", "合并的原始源文件", "涵盖内容与原生图表资产"],
        [
            ["Part 1\n11 个公开对话 Benchmark", "意图表达变体与域外划分补充方案.md\n对话系统表达与域外闲聊Benchmark候选清单.md", "TACT / FusedChat / CLINC150 / AbstentionBench / IndirectRequests / ClarifyMT / UserBench / RUT / LostInConv / C3 / Hy-MultiTurn 全表 + 概览原图"],
            ["Part 2\n长期记忆矩阵与笔记", "long_term_memory_and_paper_matrix.md（公开论文）\nexcalidraw_notes/memory/01..12.excalidraw.md", "7 篇代表论文矩阵与补充说明 + 11 篇 Excalidraw 笔记（CoALA 至 BRIDGE 及建图与向量复现）+ 26 张高清原论文图与公式卡"],
            ["Part 3\n混合与自进化 Benchmark", "excalidraw_notes/rsi/01..04.excalidraw.md", "4 篇前沿混合与自进化基准（Evo-Memory / EvoMemBench / Drift-Bench++ / PAST-Bench）+ 11 张高清原论文图与公式卡"],
        ],
        [2.25, 4.15, 6.09],
        font_pt=9.4,
    )
