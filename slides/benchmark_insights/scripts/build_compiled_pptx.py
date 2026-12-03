# -*- coding: utf-8 -*-
"""组装并生成完整融合版原生可编辑 PPTX（含全部用户表格、15 份 Excalidraw 笔记与 37 张高清原论文图）。"""
from __future__ import annotations

import logging
import pathlib
import shutil

from pptx_engine import DeckBuilder
from pptx_part12 import add_part1_intent_benchmarks
from pptx_part34 import add_part3_memory_matrix_and_notes, add_part4_rsi_and_closing

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

ROOT = pathlib.Path(__file__).resolve().parent.parent
LAVISH_DIR = ROOT.parent.parent / ".lavish"
TEMPLATE_PPTX = LAVISH_DIR / "fused_profile_and_evaluation_huawei_ppt.pptx"
OUT_PPTX = ROOT / "intent_memory_benchmark_insights.pptx"


def main() -> None:
    if not TEMPLATE_PPTX.exists():
        raise FileNotFoundError(f"Template PPTX not found: {TEMPLATE_PPTX}")

    deck = DeckBuilder(TEMPLATE_PPTX)
    deck.add_cover(
        title="意图、记忆与混合交互\nBenchmark 资料汇编",
        subtitle="完整融合 11 个公开对话 Benchmark 全表、记忆代表论文矩阵与 15 份 Excalidraw 笔记（含 37 张高清原论文图）",
        bullets=[
            "Part 1 · 11 个公开对话意图与域外闲聊 Benchmark 实测全集",
            "Part 2 · 长期记忆代表论文矩阵与 11 份记忆 Excalidraw（26 张原图）",
            "Part 3 · 4 份混合交互与自进化 Benchmark Excalidraw（11 张原图）",
        ],
        meta="纯公开 Benchmark 与代表论文实测资料汇编（不含内部故事线与意图表达自研设计表）",
    )

    # P02: 总目录页
    s_toc = deck.add_content_slide(
        "CONTENTS · 资料汇编目录",
        "全套资料结构导航（三大篇 · 11 对话基准 · 15 份 Excalidraw · 37 张原论文图）",
        "聚焦纯公开意图、记忆与混合自进化 Benchmark 实测资料与原论文架构，按三大部分清晰展开。",
    )
    s_toc.add_table(
        0.42, 1.18, 12.49, 5.36,
        ["章节", "收录主题与核心基准", "核心内容与原生图表资产"],
        [
            ["Part 1\n公开对话 Benchmark\n（11 个基准实测）", "TACT · FusedChat · CLINC150 · AbstentionBench\nIndirectRequests · ClarifyMT · UserBench\nRUT-Bench · LostInConv · C3-Bench · Hy-MultiTurn", "本地实测规模概览原图 + 全部 11 个对话 Benchmark 完整统计表、源码过渡/切分规则、12×6 歧义与用户画像、中英平行句法及正反案例"],
            ["Part 2\n长期记忆矩阵与笔记\n（11 份 Excalidraw）", "CoALA · Mem0 · Zep/Graphiti · MIRIX-2.0\nReasoningBank · REM · Memp · Memory-R1\nAgeMem · BRIDGE · 建图与普通向量复现对照", "三类记忆认知补充说明 + 11 篇 Excalidraw 全集（26 张高清原论文架构图与公式卡、五阶段生命周期、实证数据与能力反转/呈现诊断）"],
            ["Part 3\n混合与自进化基准\n（4 份 Excalidraw）", "Evo-Memory (2025) · EvoMemBench (2026)\nDrift-Bench++ (2026) · PAST-Bench (2026)", "4 篇前沿混合交互与自进化基准（11 张高清原论文架构图与公式卡、五步评测管线、GRIP 诊断、同分不同路归因与线上生产实证）"],
        ],
        [2.25, 4.35, 5.89],
        font_pt=9.4,
    )

    add_part1_intent_benchmarks(deck)
    add_part3_memory_matrix_and_notes(deck)
    add_part4_rsi_and_closing(deck)

    deck.save(OUT_PPTX)
    if LAVISH_DIR.exists():
        shutil.copy2(OUT_PPTX, LAVISH_DIR / OUT_PPTX.name)
        logger.info("Synced PPTX to %s", LAVISH_DIR)


if __name__ == "__main__":
    main()
