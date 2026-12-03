# -*- coding: utf-8 -*-
"""将 2 页华为技术项目风格 HTML PPT（deck-model.json）同步生成为原生可编辑 16:9 华为模板 PPTX。"""
from __future__ import annotations

import json
import logging
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "benchmark_insights" / "scripts"))
from pptx_engine import DeckBuilder, SlideBuilder, emu

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

OUT_DIR = pathlib.Path(r"d:\coding\sharing\slides\telecom_benchmark_2page\output")
LAVISH_DIR = pathlib.Path(r"d:\coding\sharing\.lavish")
TEMPLATE_PPTX = LAVISH_DIR / "fused_profile_and_evaluation_huawei_ppt.pptx"
HW_LOGO = pathlib.Path(r"C:\Users\Administrator\.gemini\config\skills\huawei-html-ppt\assets\huawei-logo.png")

HW_RED = "C00000"
HW_INK = "1D1D1A"
HW_MUTED = "666666"
HW_LINE = "AEB8C0"
HW_PANEL = "F2F4F6"


def render_hw_slide(sb: SlideBuilder, slide_data: dict, chapter: str, idx: int, total: int) -> None:
    """按华为技术项目 1280x720 规范映射到 13.333x7.5 in 原生可编辑 PowerPoint 对象。"""
    # Eyebrow
    sb.add_textbox(8.5, 0.08, 4.41, 0.24, [
        {"runs": [(chapter, 8.5, False, HW_MUTED)], "align": "r", "spc_aft": 0.0}
    ], pad=(0.02, 0.0, 0.02, 0.0))

    # Red Title + Head Rule
    sb.add_textbox(0.42, 0.26, 12.49, 0.48, [
        {"runs": [(slide_data["title"], 22.0, True, HW_RED)], "spc_aft": 0.0}
    ], anchor="ctr", pad=(0.02, 0.0, 0.02, 0.0))
    sb.add_rect(0.42, 0.80, 12.49, 0.025, fill=HW_RED)

    # Top Paired Summary (挑战/目标 或 目标/进展)
    labels = slide_data["labels"]
    summaries = slide_data["summary"]
    pair_w = (12.49 - 0.18) / 2.0
    for i in range(2):
        px = 0.42 + i * (pair_w + 0.18)
        sb.add_rect(px, 0.96, pair_w, 0.92, fill=HW_PANEL)
        sb.add_rect(px, 0.96, 0.45, 0.92, fill=HW_RED)
        vert_label = "\n".join(list(labels[i]))
        sb.add_textbox(px, 0.96, 0.45, 0.92, [
            {"runs": [(vert_label, 13.0, True, "FFFFFF")], "align": "ctr", "spc_aft": 0.0, "line_spc": 105000}
        ], anchor="ctr", pad=(0.02, 0.02, 0.02, 0.02))
        sb.add_textbox(px + 0.52, 0.98, pair_w - 0.60, 0.88, [
            {"runs": [(summaries[i], 12.5, False, HW_INK)], "spc_aft": 0.0, "line_spc": 122000}
        ], anchor="ctr", pad=(0.04, 0.02, 0.04, 0.02))

    # Panels
    p_widths = slide_data.get("panel_widths", [1.0, 1.0])
    total_pw = sum(p_widths)
    gap = 0.22
    avail_w = 12.49 - gap * (len(p_widths) - 1)
    cur_x = 0.42
    frame_y = 2.12
    frame_h = 4.78

    for panel, pw in zip(slide_data["panels"], p_widths):
        w = avail_w * (pw / total_pw)
        # Outer thin frame
        sb.add_rect(cur_x, frame_y, w, frame_h, fill="FFFFFF", line_color=HW_LINE, line_pt=1.0)
        # Riding white-backed title
        title_txt = panel["title"]
        title_w = min(w - 0.30, max(2.2, len(title_txt) * 0.205))
        sb.add_textbox(cur_x + 0.18, frame_y - 0.16, title_w, 0.30, [
            {"runs": [(title_txt, 14.0, True, HW_INK)], "spc_aft": 0.0}
        ], fill="FFFFFF", anchor="ctr", pad=(0.06, 0.0, 0.06, 0.0))

        # Blocks (table + optional finding callout)
        has_finding = any(b["type"] == "text" for b in panel["blocks"])
        tbl_h = (frame_h - 0.96) if has_finding else (frame_h - 0.38)
        for blk in panel["blocks"]:
            if blk["type"] == "table":
                sb.add_table(
                    cur_x + 0.14, frame_y + 0.24, w - 0.28, tbl_h,
                    headers=blk["headers"],
                    rows=blk["rows"],
                    col_ratios=blk["widths"],
                    font_pt=9.6,
                    header_bg=HW_RED,
                )
            elif blk["type"] == "text":
                fy = frame_y + 0.24 + tbl_h + 0.10
                fh = frame_y + frame_h - fy - 0.10
                sb.add_rect(cur_x + 0.14, fy, 0.05, fh, fill=HW_RED)
                sb.add_textbox(cur_x + 0.24, fy, w - 0.38, fh, [
                    {"runs": [(blk["text"], 10.5, True, HW_INK)], "spc_aft": 0.0, "line_spc": 118000}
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
    deck.save(out_pptx)
    if LAVISH_DIR.exists():
        shutil.copy2(out_pptx, LAVISH_DIR / "telecom_benchmark_2page_huawei_ppt.pptx")
        logger.info("Synced PPTX to %s", LAVISH_DIR)


if __name__ == "__main__":
    main()
