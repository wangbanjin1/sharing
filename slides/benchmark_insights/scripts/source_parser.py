# -*- coding: utf-8 -*-
"""直接解析用户已有的 Markdown 表格、Excel 统一表与 15 份 Excalidraw 笔记（含 38 张高清原图与公式卡）。"""
from __future__ import annotations

import logging
import pathlib
import re
from dataclasses import dataclass, field

import openpyxl

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

SLIDES_ROOT = pathlib.Path(r"d:\coding\sharing\slides")
EXCALIDRAW_ROOT = SLIDES_ROOT / "excalidraw_notes"
STORYLINE_XLSX = SLIDES_ROOT / "storyline_methodology" / "storyline_and_intent_unified_table.xlsx"
INTENT_MD = EXCALIDRAW_ROOT / "architecture" / "意图表达变体与域外划分补充方案.md"
CANDIDATE_MD = EXCALIDRAW_ROOT / "architecture" / "对话系统表达与域外闲聊Benchmark候选清单.md"
MEMORY_MATRIX_MD = SLIDES_ROOT / "connectivity_agent_memory" / "long_term_memory_and_paper_matrix.md"


def polish_text(text: str) -> str:
    """轻量用词润色：去除 Excalidraw 锚点、修复断行、替换 vs. 为中文对比，保留全部原始事实与数据。"""
    s = re.sub(r"\s*\^txt_\w+\s*$", "", text.strip())
    lines = [ln.rstrip() for ln in s.splitlines()]
    merged: list[str] = []
    for ln in lines:
        stripped = ln.strip()
        if not stripped:
            continue
        is_new_item = bool(re.match(r"^(•|◦|-|\*|\d+\.|①|②|③|④|⑤|⑥|【)", stripped))
        if not merged or is_new_item:
            merged.append(stripped)
        else:
            prev = merged[-1]
            if prev.endswith(("；", "。", "：", "！", "？")):
                merged.append(stripped)
            else:
                sep = (
                    " "
                    if (prev[-1].isascii() and prev[-1].isalnum() and stripped[0].isascii() and stripped[0].isalnum())
                    else ""
                )
                merged[-1] = prev + sep + stripped
    out = "\n".join(merged)
    out = re.sub(r"\bvs\.\s*", "对比 ", out, flags=re.I)
    out = re.sub(r"\s+vs\s+", " 对比 ", out, flags=re.I)
    out = out.replace("全景架构", "整体架构").replace("全景", "总览")
    return out


@dataclass
class PipelineGroup:
    title: str
    subtitle: str
    steps: list[tuple[str, str, str]] = field(default_factory=list)


@dataclass
class ExcalidrawNote:
    slug: str
    category: str  # "memory" or "rsi"
    file_path: pathlib.Path
    title: str
    subtitle: str
    badges: list[tuple[str, str]] = field(default_factory=list)
    figures: list[tuple[pathlib.Path, str, str]] = field(default_factory=list)
    eq_images: list[pathlib.Path] = field(default_factory=list)
    core_heading: str = ""
    core_sections: list[tuple[str, str]] = field(default_factory=list)
    pipelines: list[PipelineGroup] = field(default_factory=list)
    empirical_title: str = ""
    empirical_body: str = ""
    insight_title: str = ""
    insight_body: str = ""
    extra_sections: list[tuple[str, str]] = field(default_factory=list)


EXTRA_ASSETS: dict[str, dict[str, list[str]]] = {
    "01_CoALA_2024": {"figs": ["coala_2024_fig4_cognitive_arch.png", "coala_2024_fig5_action_space.png"], "eqs": []},
    "02_Mem0_2025": {"figs": ["mem0_2025_fig1_base_pipeline.png", "mem0_2025_fig2_graph_pipeline.png"], "eqs": ["mem0_2025_eq_inputs.png"]},
    "03_Zep_Graphiti_2025": {"figs": ["zep_2025_fig1_temporal_kg.png"], "eqs": ["zep_2025_eq_bitemporal.png"]},
    "04_MIRIX_2_0_2026": {"figs": ["mirix2_2026_fig1_overview.png"], "eqs": []},
    "05_ReasoningBank_2025": {"figs": ["reasoningbank_2025_fig1_main.png", "reasoningbank_2025_fig2_matts.png"], "eqs": []},
    "06_REM_2026": {"figs": ["rem_2026_fig1_arch.png"], "eqs": []},
    "07_Memp_2026": {"figs": ["memp_2026_fig1_method.png"], "eqs": []},
    "08_Memory_R1_2026": {"figs": ["memory_r1_2026_fig2_pipeline.png", "memory_r1_2026_fig1_usecase.png"], "eqs": ["memr1_2026_eq_policy.png"]},
    "09_AgeMem_2026": {"figs": ["agemem_2026_fig1_framework.png"], "eqs": ["agemem_2026_eq_reward.png"]},
    "11_BRIDGE_2026": {
        "figs": [
            "bridge_2026_fig1_arch_probes.png",
            "bridge_2026_fig2_ablation_heatmap.png",
            "bridge_2026_fig3_reversal_and_top_of_context.png",
        ],
        "eqs": ["bridge_2026_eq_rrf_card.png"],
    },
    "12_Graph_vs_Vector_Memory_Analysis": {
        "figs": [
            "graph_vs_vector_fig0_mechanism_and_structure.png",
            "graph_vs_vector_fig1_topology_compare.png",
            "graph_vs_vector_fig2_benchmark_bars.png",
        ],
        "eqs": ["graph_vs_vector_eq_compare.png"],
    },
    "01_Evo_Memory_2025": {
        "figs": ["evo_memory_2025_fig1_recall_reuse.png", "evo_memory_2025_fig2_remem_loop.png"],
        "eqs": ["evo_memory_2025_eq_loop.png"],
    },
    "02_EvoMemBench_2026": {"figs": ["evomembench_2026_fig1_overview.png"], "eqs": ["evomembench_2026_eq_form.png"]},
    "03_Drift_Bench_Plus_2026": {
        "figs": ["drift_bench_plus_2026_fig1_task.png", "drift_bench_plus_2026_fig2_pipeline.png"],
        "eqs": ["drift_bench_plus_2026_eq_grip.png"],
    },
    "04_PAST_Bench_2026": {
        "figs": ["past_bench_2026_fig1_overview.png", "past_bench_2026_fig2_distribution.png"],
        "eqs": ["past_bench_2026_eq_attr.png"],
    },
}


def _is_pipeline_header(txt: str) -> bool:
    if len(txt) > 95 or txt.startswith("•") or re.match(r"^(图\s*\d+|\d+\.\s)", txt):
        return False
    return any(k in txt for k in ("全生命周期", "生命周期（", "流水线（", "流水线：", "评测管线（", "逐环节拆解（"))


def _is_empirical_header(txt: str) -> bool:
    if len(txt) > 85 or txt.startswith("•"):
        return False
    return any(k in txt for k in ("实证结论", "实证数据", "实证特点", "核心实证", "实测核心结论", "参考阈值与案例", "原论文示例"))


def _is_insight_header(txt: str) -> bool:
    if len(txt) > 85 or txt.startswith("•"):
        return False
    return any(k in txt for k in ("启发", "落地架构建议"))


def parse_excalidraw_note(path: pathlib.Path, category: str) -> ExcalidrawNote:
    """结构化解析单份 Excalidraw Markdown 笔记，完整保留原论文图、公式卡、核心设计、多套生命周期与实证结论。"""
    raw = path.read_text(encoding="utf-8")
    m = re.search(r"## Text Elements\s*(.*?)\s*## Embedded Files", raw, flags=re.S)
    if not m:
        raise ValueError(f"Missing Text Elements in {path}")
    raw_blocks = [b.strip() for b in re.split(r"\n\s*\n", m.group(1).strip()) if b.strip()]
    blocks = [polish_text(b) for b in raw_blocks]

    slug = path.name.replace(".excalidraw.md", "")
    assets_dir = path.parent / "assets"
    note = ExcalidrawNote(
        slug=slug,
        category=category,
        file_path=path,
        title=blocks[0] if len(blocks) > 0 else slug,
        subtitle=blocks[1] if len(blocks) > 1 else "",
    )
    if len(blocks) >= 8:
        for i in (2, 4, 6):
            note.badges.append((blocks[i], blocks[i + 1]))

    # 提取图题与图注，记录已消费索引
    fig_captions: list[tuple[str, str]] = []
    consumed: set[int] = set(range(min(8, len(blocks))))
    for i in range(8, len(blocks)):
        b = blocks[i]
        if re.match(r"^图\s*\d+\s*[·：:]", b):
            desc = blocks[i + 1] if (i + 1 < len(blocks) and not re.match(r"^(图\s*\d+|\d+\.\s)", blocks[i + 1])) else ""
            fig_captions.append((b, desc))
            consumed.add(i)
            if desc:
                consumed.add(i + 1)
        elif ("原论文核心架构图" in b or "核心架构图" in b or "实测图（" in b) and i <= 10:
            consumed.add(i)
            if i + 1 < len(blocks) and not re.match(r"^图\s*\d+", blocks[i + 1]):
                consumed.add(i + 1)

    asset_cfg = EXTRA_ASSETS.get(slug, {"figs": [], "eqs": []})
    for idx, fname in enumerate(asset_cfg["figs"]):
        fpath = assets_dir / fname
        if fpath.exists():
            cap_t = fig_captions[idx][0] if idx < len(fig_captions) else f"图 {idx + 1} · 原论文核心图"
            cap_d = fig_captions[idx][1] if idx < len(fig_captions) else ""
            note.figures.append((fpath, cap_t, cap_d))
    for fname in asset_cfg["eqs"]:
        epath = assets_dir / fname
        if epath.exists():
            note.eq_images.append(epath)

    rem = [blocks[i] for i in range(8, len(blocks)) if i not in consumed]

    # 定位第一个流水线、第一个实证/启发尾区
    pipe_starts = [idx for idx, txt in enumerate(rem) if _is_pipeline_header(txt)]
    tail_idx = len(rem)
    for idx, txt in enumerate(rem):
        if _is_empirical_header(txt) or _is_insight_header(txt):
            tail_idx = idx
            break

    # 1. 核心定位块（在第一个流水线之前）
    core_end = pipe_starts[0] if pipe_starts else tail_idx
    core_slice = rem[:core_end]
    if core_slice and not re.match(r"^\d+\.\s", core_slice[0]):
        note.core_heading = core_slice[0]
    i = 0
    while i < len(core_slice):
        cur = core_slice[i]
        if re.match(r"^[1-5]\.\s+", cur):
            nxt = core_slice[i + 1] if (i + 1 < len(core_slice) and not re.match(r"^[1-5]\.\s+", core_slice[i + 1])) else ""
            if nxt:
                note.core_sections.append((cur, nxt))
                i += 2
                continue
        i += 1

    # 2. 全部流水线组（支持 CoALA/Zep/MIRIX 的多套记忆生命周期）
    for p_ord, p_start in enumerate(pipe_starts):
        p_end = pipe_starts[p_ord + 1] if (p_ord + 1 < len(pipe_starts)) else tail_idx
        p_slice = rem[p_start:p_end]
        pg_title = p_slice[0]
        pg_sub = ""
        start_k = 1
        if len(p_slice) > 1 and not re.match(r"^[1-5]\.\s+", p_slice[1]):
            pg_sub = p_slice[1]
            start_k = 2
        pg = PipelineGroup(title=pg_title, subtitle=pg_sub)
        cur_t, cur_s, cur_lines = "", "", []
        for txt in p_slice[start_k:]:
            if re.match(r"^[1-5]\.\s+", txt) and len(txt) <= 38 and "：" not in txt:
                if cur_t:
                    pg.steps.append((cur_t, cur_s, "\n".join(cur_lines)))
                cur_t, cur_s, cur_lines = txt, "", []
            elif cur_t:
                if not cur_s and len(txt) <= 30 and not txt.startswith("•"):
                    cur_s = txt
                else:
                    cur_lines.append(txt)
        if cur_t:
            pg.steps.append((cur_t, cur_s, "\n".join(cur_lines)))
        note.pipelines.append(pg)

    # 3. 尾区：实证结论、启发与补充说明
    tail_slice = rem[tail_idx:]
    i = 0
    while i < len(tail_slice):
        cur = tail_slice[i]
        nxt = tail_slice[i + 1] if i + 1 < len(tail_slice) else ""
        if _is_empirical_header(cur) and not note.empirical_body and nxt:
            note.empirical_title = cur
            note.empirical_body = nxt
            i += 2
        elif _is_insight_header(cur) and not note.insight_body and nxt:
            note.insight_title = cur
            note.insight_body = nxt
            i += 2
        elif nxt and len(cur) <= 68 and len(nxt) >= 20:
            note.extra_sections.append((cur, nxt))
            i += 2
        else:
            i += 1

    return note


def load_all_excalidraw_notes() -> tuple[list[ExcalidrawNote], list[ExcalidrawNote]]:
    mem_notes = [
        parse_excalidraw_note(p, "memory")
        for p in sorted((EXCALIDRAW_ROOT / "memory").glob("*.excalidraw.md"))
    ]
    rsi_notes = [
        parse_excalidraw_note(p, "rsi")
        for p in sorted((EXCALIDRAW_ROOT / "rsi").glob("*.excalidraw.md"))
    ]
    return mem_notes, rsi_notes


def load_excel_sheet(xlsx_path: pathlib.Path, sheet_name: str, max_cols: int | None = None) -> tuple[str, list[str], list[list[str]]]:
    """读取 Excel 工作表并自动填充纵向合并单元格分组值。"""
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    ws = wb[sheet_name]
    merged_vals: dict[tuple[int, int], str] = {}
    for rng in ws.merged_cells.ranges:
        top_val = ws.cell(rng.min_row, rng.min_col).value
        if top_val is not None:
            for r in range(rng.min_row, rng.max_row + 1):
                for c in range(rng.min_col, rng.max_col + 1):
                    merged_vals[(r, c)] = str(top_val).strip()

    all_rows: list[list[str]] = []
    ncol = min(ws.max_column, max_cols) if max_cols else ws.max_column
    for r in range(1, ws.max_row + 1):
        row_vals = []
        for c in range(1, ncol + 1):
            v = ws.cell(r, c).value
            if v is None and (r, c) in merged_vals:
                v = merged_vals[(r, c)]
            s = "" if v is None else str(v).strip()
            s = re.sub(r"\bvs\.\s*", "对比 ", s, flags=re.I)
            row_vals.append(s)
        if any(row_vals):
            all_rows.append(row_vals)

    banner = all_rows[0][0] if all_rows else ""
    headers = all_rows[1] if len(all_rows) > 1 else []
    while headers and not headers[-1] and all(not r[-1] for r in all_rows[2:]):
        headers.pop()
        for r in all_rows[2:]:
            r.pop()
    body = all_rows[2:] if len(all_rows) > 2 else []
    return banner, headers, body


if __name__ == "__main__":
    mem_notes, rsi_notes = load_all_excalidraw_notes()
    for n in mem_notes + rsi_notes:
        p_counts = [len(pg.steps) for pg in n.pipelines]
        logger.info(
            "%-36s | figs=%d eqs=%d core=%d pipes=%s emp=%d ins=%d extra=%d",
            n.slug, len(n.figures), len(n.eq_images), len(n.core_sections),
            p_counts, int(bool(n.empirical_body)), int(bool(n.insight_body)), len(n.extra_sections),
        )
