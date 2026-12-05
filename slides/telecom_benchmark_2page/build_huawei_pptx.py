# -*- coding: utf-8 -*-
"""将 2 页华为技术项目风格 HTML PPT（deck-model.json）同步生成为原生可编辑 16:9 华为模板 PPTX。"""
from __future__ import annotations

import json
import logging
import pathlib
import re
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "benchmark_insights" / "scripts"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_backup_slide import add_bw_table, render_backup2_pptx, render_backup_pptx
from native_algo_pptx import add_native_six_step_diagram
from pptx_engine import DeckBuilder, SlideBuilder, emu
from render_evalbench_chart import add_native_evalbench_chart

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent.parent
OUT_DIR = BASE_DIR / "output"
LAVISH_DIR = REPO_ROOT / ".lavish"
TEMPLATE_PPTX = LAVISH_DIR / "fused_profile_and_evaluation_huawei_ppt.pptx"
HW_LOGO = REPO_ROOT / ".agents" / "skills" / "huawei-html-ppt" / "assets" / "huawei-logo.png"

HW_RED = "C00000"
HW_INK = "1D1D1A"
HW_MUTED = "666666"
HW_LINE = "AEB8C0"
HW_PANEL = "F2F4F6"


def parse_runs(text: str, pt: float, base_bold: bool = False, base_color: str = HW_INK) -> list[tuple[str, float, bool, str]]:
    """Split [[...]] markers into native Huawei Red Bold PowerPoint runs."""
    out: list[tuple[str, float, bool, str]] = []
    for part in re.split(r"(\[\[.*?\]\])", text):
        if not part:
            continue
        if part.startswith("[[") and part.endswith("]]"):
            out.append((part[2:-2], pt, True, HW_RED))
        else:
            out.append((part, pt, base_bold, base_color))
    return out or [(text, pt, base_bold, base_color)]


def strip_markers(text: str) -> str:
    return re.sub(r"\[\[(.*?)\]\]", r"\1", text)


def render_hw_slide(sb: SlideBuilder, slide_data: dict, chapter: str, idx: int, total: int) -> None:
    """按华为技术项目 1280x720 规范映射到 13.333x7.5 in 原生可编辑 PowerPoint 对象。"""
    # Eyebrow
    sb.add_textbox(8.5, 0.08, 4.41, 0.24, [
        {"runs": [(chapter, 8.5, False, HW_MUTED)], "align": "r", "spc_aft": 0.0}
    ], pad=(0.02, 0.0, 0.02, 0.0))

    # Red Title + Head Rule (slightly more compact for rich content density)
    sb.add_textbox(0.42, 0.24, 12.49, 0.44, [
        {"runs": [(slide_data["title"], 19.5, True, HW_RED)], "spc_aft": 0.0}
    ], anchor="ctr", pad=(0.02, 0.0, 0.02, 0.0))
    sb.add_rect(0.42, 0.72, 12.49, 0.025, fill=HW_RED)

    # Top Paired Summary (挑战/目标 或 目标/进展)
    labels = slide_data["labels"]
    summaries = slide_data["summary"]
    pair_w = (12.49 - 0.18) / 2.0
    for i in range(2):
        px = 0.42 + i * (pair_w + 0.18)
        sb.add_rect(px, 0.86, pair_w, 0.88, fill=HW_PANEL)
        sb.add_rect(px, 0.86, 0.42, 0.88, fill=HW_RED)
        vert_label = "\n".join(list(labels[i]))
        sb.add_textbox(px, 0.86, 0.42, 0.88, [
            {"runs": [(vert_label, 12.5, True, "FFFFFF")], "align": "ctr", "spc_aft": 0.0, "line_spc": 105000}
        ], anchor="ctr", pad=(0.02, 0.02, 0.02, 0.02))
        sb.add_textbox(px + 0.48, 0.88, pair_w - 0.56, 0.84, [
            {"runs": parse_runs(summaries[i], 11.0, False, HW_INK), "spc_aft": 0.0, "line_spc": 118000}
        ], anchor="ctr", pad=(0.04, 0.02, 0.04, 0.02))

    # Panels
    p_widths = slide_data.get("panel_widths", [1.0, 1.0])
    total_pw = sum(p_widths)
    gap = 0.20
    avail_w = 12.49 - gap * (len(p_widths) - 1)
    cur_x = 0.42
    frame_y = 1.98
    frame_h = 4.92

    for panel, pw in zip(slide_data["panels"], p_widths):
        w = avail_w * (pw / total_pw)
        sb.add_rect(cur_x, frame_y, w, frame_h, fill="FFFFFF", line_color=HW_INK, line_pt=1.0)
        title_txt = panel["title"]
        title_w = min(w - 0.20, max(2.2, len(title_txt) * 0.175))
        sb.add_textbox(cur_x + 0.14, frame_y - 0.15, title_w, 0.28, [
            {"runs": [(title_txt, 12.0, True, HW_RED)], "spc_aft": 0.0}
        ], fill="FFFFFF", anchor="ctr", pad=(0.05, 0.0, 0.05, 0.0))

        blocks = panel["blocks"]
        has_finding = any(b["type"] == "text" for b in blocks)
        has_bullets = any(b["type"] == "bullets" for b in blocks)
        has_image = any(b["type"] == "image" for b in blocks)
        cur_y = frame_y + 0.20
        for blk in blocks:
            if blk["type"] == "image":
                img_path = pathlib.Path(blk["path"])
                if len(blocks) == 1:
                    img_h = frame_h - 0.34
                else:
                    img_h = min(2.35, float(blk.get("height", 212)) / 96.0)
                if img_path.name == "construction_algo_diagram.png":
                    add_native_six_step_diagram(sb, cur_x + 0.10, cur_y, w - 0.20, img_h)
                elif img_path.name == "evalbench_v4_metrics_chart.png":
                    add_native_evalbench_chart(sb, cur_x + 0.08, cur_y, w - 0.16, img_h)
                elif img_path.exists():
                    sb.add_image(cur_x + 0.12, cur_y, w - 0.24, img_h, img_path)
                cur_y += img_h + 0.10
            elif blk["type"] == "table":
                reserve = 0.64 if has_finding else (1.52 if has_bullets else 0.12)
                rem_h = frame_y + frame_h - cur_y - reserve
                add_bw_table(
                    sb, cur_x + 0.10, cur_y, w - 0.20, max(1.4, rem_h),
                    headers=blk["headers"],
                    rows=blk["rows"],
                    col_ratios=blk["widths"],
                    font_pt=8.1 if len(blk["rows"]) >= 5 else 8.2,
                )
                cur_y += rem_h + 0.08
            elif blk["type"] == "bullets":
                bh = max(0.8, frame_y + frame_h - cur_y - 0.10)
                paras = [
                    {"runs": parse_runs(f"• {it}", 8.4, False, HW_INK), "spc_aft": 2.5, "line_spc": 114000}
                    for it in blk["items"]
                ]
                sb.add_textbox(cur_x + 0.14, cur_y, w - 0.28, bh, paras, anchor="t", pad=(0.04, 0.02, 0.04, 0.02))
                cur_y += bh
            elif blk["type"] == "text":
                fh = max(0.45, frame_y + frame_h - cur_y - 0.08)
                sb.add_rect(cur_x + 0.12, cur_y, 0.05, fh, fill=HW_RED)
                sb.add_textbox(cur_x + 0.22, cur_y, w - 0.34, fh, [
                    {"runs": parse_runs(blk["text"], 9.2, True, HW_INK), "spc_aft": 0.0, "line_spc": 115000}
                ], anchor="ctr", pad=(0.04, 0.02, 0.04, 0.02))
        cur_x += w + gap

    # Footer + Huawei Logo
    sb.add_textbox(0.42, 7.06, 5.0, 0.28, [
        {"runs": [(f"{idx:02d} / {total:02d}    Huawei Confidential", 8.5, False, HW_MUTED)], "spc_aft": 0.0}
    ], anchor="ctr", pad=(0.0, 0.0, 0.0, 0.0))
    if HW_LOGO.exists():
        sb.add_image(11.75, 7.02, 1.16, 0.32, HW_LOGO)


def main() -> None:
    spec = json.loads((OUT_DIR / "deck-model.json").read_text(encoding="utf-8"))
    deck = DeckBuilder(TEMPLATE_PPTX)
    slides = spec["slides"]
    for idx, sdata in enumerate(slides, start=1):
        sb = deck.new_slide(bg_color="FFFFFF")
        render_hw_slide(sb, sdata, spec.get("chapter", "技术项目风格"), idx, len(slides))

    # Avoid DeckBuilder adding duplicate footers
    out_pptx = OUT_DIR / f"{spec['title']}.pptx"
    deck.finalize_footers = lambda: None  # type: ignore[method-assign]
    saved_pptx = out_pptx
    try:
        deck.save(out_pptx)
    except (PermissionError, OSError):
        saved_pptx = OUT_DIR / f"{spec['title']}_latest.pptx"
        logger.warning("%s is currently open/locked; writing fallback PPTX -> %s", out_pptx.name, saved_pptx.name)
        deck.save(saved_pptx)
    if LAVISH_DIR.exists():
        try:
            shutil.copy2(saved_pptx, LAVISH_DIR / "telecom_benchmark_2page_huawei_ppt.pptx")
            logger.info("Synced PPTX to %s", LAVISH_DIR)
        except (PermissionError, OSError):
            logger.warning("Lavish PPTX is currently locked; skipping sync")

    # Also export a 4-page complete deck (2 main pages + 2 Backup pages: factor matrix + USER_004 sample)
    full4 = DeckBuilder(TEMPLATE_PPTX)
    for idx, sdata in enumerate(slides, start=1):
        sb4 = full4.new_slide(bg_color="FFFFFF")
        render_hw_slide(sb4, sdata, spec.get("chapter", "技术项目风格"), idx, len(slides))
    render_backup_pptx(full4.new_slide(bg_color="FFFFFF"), footer_label="Backup 01    Huawei Confidential")
    render_backup2_pptx(full4.new_slide(bg_color="FFFFFF"), footer_label="Backup 02    Huawei Confidential")
    full4.finalize_footers = lambda: None  # type: ignore[method-assign]
    full4_out = OUT_DIR / f"{spec['title']}_含2页附录4页完整版.pptx"
    try:
        full4.save(full4_out)
        logger.info("Saved 4-page complete editable PPTX -> %s", full4_out.name)
    except (PermissionError, OSError):
        full4_alt = OUT_DIR / f"{spec['title']}_含2页附录4页完整版_latest.pptx"
        full4.save(full4_alt)
        logger.warning("%s is currently open/locked; saved -> %s", full4_out.name, full4_alt.name)

    # Also export a standalone 1-page full-canvas editable diagram PPTX for direct copy-paste into any deck
    solo = DeckBuilder(TEMPLATE_PPTX)
    solo_sb = solo.new_slide(bg_color="FFFFFF")
    add_native_six_step_diagram(solo_sb, 0.45, 0.38, 12.43, 6.74)
    solo.finalize_footers = lambda: None  # type: ignore[method-assign]
    solo_out = OUT_DIR / "六步核心构造算法_可编辑矢量图.pptx"
    solo.save(solo_out)
    logger.info("Saved standalone editable vector diagram PPTX -> %s", solo_out.name)


if __name__ == "__main__":
    main()
