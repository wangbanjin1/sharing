# -*- coding: utf-8 -*-
"""Render EvalBench Studio (batch_01_minimal_6u) coverage KPI strip + target-vs-actual ratio bar chart
as both SVG/PNG (for HTML/PDF) and 100% native editable PowerPoint shapes (<p:grpSp>)."""
from __future__ import annotations

import html
import logging
import pathlib
import subprocess
import sys
import tempfile

import pymupdf as fitz

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "benchmark_insights" / "scripts"))
from pptx_engine import SlideBuilder, _para_xml, emu  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

PNG_OUT = BASE / "evalbench_v4_metrics_chart.png"
SVG_OUT = BASE / "evalbench_v4_metrics_chart.svg"

W, H = 640, 310
INK = "#111111"
MUTED = "#555555"
RED = "#C00000"
BAR_BG = "#EBECEF"
FONT = "Microsoft YaHei, PingFang SC, Arial, sans-serif"

KPIS = [
    ("25 / 25", "记忆评测细项", True),
    ("16 / 17", "意图表达细项", False),
    ("21 / 21", "交互模式覆盖", True),
    ("30 / 57", "人工已复核(0问题)", True),
]

# (label, actual_pct, target_pct, target_text, accent_red)
RATIOS = [
    ("网元单据占比", 79.8, 65.0, "目标 ≥65%", True),
    ("自然语言输入", 70.2, 70.0, "目标 70%", False),
    ("正向样例占比", 59.7, 60.0, "目标 60%", False),
    ("一题多考占比", 54.4, 55.0, "目标 55%", False),
    ("需记忆题占比", 43.9, 50.0, "目标 50%", False),
    ("半结构化输入", 29.8, 30.0, "目标 30%", True),
]


def render_svg() -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}px" height="{H}px" viewBox="0 0 {W} {H}" style="background:#ffffff;">',
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>',
    ]

    # Top 4 KPI cards
    kw = 148
    kgap = 10
    kx0 = 9
    for idx, (val, lbl, is_red) in enumerate(KPIS):
        x = kx0 + idx * (kw + kgap)
        parts.append(f'<rect x="{x}" y="8" width="{kw}" height="62" rx="5" fill="#FFFFFF" stroke="{INK}" stroke-width="1.6"/>')
        parts.append(f'<rect x="{x}" y="8" width="{kw}" height="5" rx="2" fill="{RED if is_red else INK}"/>')
        parts.append(
            f'<text x="{x + kw/2}" y="40" text-anchor="middle" font-family="{FONT}" font-size="20" '
            f'font-weight="700" fill="{RED if is_red else INK}">{html.escape(val)}</text>'
        )
        parts.append(
            f'<text x="{x + kw/2}" y="61" text-anchor="middle" font-family="{FONT}" font-size="12" '
            f'font-weight="700" fill="{MUTED}">{html.escape(lbl)}</text>'
        )

    # Subtitle bar for ratio section
    parts.append(
        f'<text x="10" y="96" font-family="{FONT}" font-size="13.5" font-weight="700" fill="{INK}">'
        f'首批最小集（batch_01_minimal_6u · 6 户 57 题）实测占比对比目标</text>'
    )
    parts.append(
        f'<text x="{W - 10}" y="96" text-anchor="end" font-family="{FONT}" font-size="11.5" fill="{MUTED}">'
        f'竖线 = 目标基线 · 红硬错 0 · 泄题 0</text>'
    )

    # 6 horizontal target-vs-actual bars
    bx = 126
    bw = 344
    y0 = 112
    row_step = 32
    for idx, (lbl, act, tgt, tgt_txt, is_red) in enumerate(RATIOS):
        y = y0 + idx * row_step
        parts.append(
            f'<text x="{bx - 10}" y="{y + 15}" text-anchor="end" font-family="{FONT}" font-size="13" '
            f'font-weight="700" fill="{INK}">{html.escape(lbl)}</text>'
        )
        parts.append(f'<rect x="{bx}" y="{y + 2}" width="{bw}" height="17" rx="3" fill="{BAR_BG}" stroke="#CCCCCC" stroke-width="0.8"/>')
        fw = bw * (act / 100.0)
        fill_c = RED if is_red else "#222222"
        parts.append(f'<rect x="{bx}" y="{y + 2}" width="{fw:.1f}" height="17" rx="3" fill="{fill_c}"/>')
        tx = bx + bw * (tgt / 100.0)
        parts.append(f'<line x1="{tx:.1f}" y1="{y - 1}" x2="{tx:.1f}" y2="{y + 22}" stroke="{INK}" stroke-width="2.2"/>')
        parts.append(
            f'<text x="{bx + bw + 10}" y="{y + 15}" font-family="{FONT}" font-size="13" font-weight="700" '
            f'fill="{RED if is_red else INK}">{act:.1f}%</text>'
        )
        parts.append(
            f'<text x="{W - 10}" y="{y + 15}" text-anchor="end" font-family="{FONT}" font-size="11.8" '
            f'fill="{MUTED}">({html.escape(tgt_txt)})</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts)


def add_native_evalbench_chart(sb: SlideBuilder, gx: float, gy: float, gw: float, gh: float) -> None:
    """Render the same KPI cards + target-vs-actual bars as 100% native editable PowerPoint shapes (<p:grpSp>)."""
    sx = gw / float(W)
    sy = gh / float(H)
    scale = min(gw / 5.05, gh / 2.45)

    def mx(px: float) -> float:
        return gx + px * sx

    def my(py: float) -> float:
        return gy + py * sy

    def rect_xml(x: float, y: float, w: float, h: float, fill: str, line: str | None = None, lpt: float = 0.9, rnd: bool = False) -> str:
        sid = sb._alloc_id()
        geom = "roundRect" if rnd else "rect"
        av = '<a:avLst><a:gd name="adj" fmla="val 8000"/></a:avLst>' if rnd else "<a:avLst/>"
        ln = (
            f'<a:ln w="{int(round(lpt * 12700))}"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>'
            if line else "<a:ln><a:noFill/></a:ln>"
        )
        return (
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="ChartShape {sid}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{geom}">{av}</a:prstGeom>'
            f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>{ln}</p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody></p:sp>'
        )

    def txt_xml(x: float, y: float, w: float, h: float, text: str, pt: float, bold: bool, color: str, align: str = "l") -> str:
        sid = sb._alloc_id()
        sb._record_text(text)
        p_xml = _para_xml([(text, pt, bold, color)], align=align, line_spc_pct=105000, spc_aft_pt=0.0)
        return (
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="ChartTxt {sid}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"/><a:lstStyle/>{p_xml}</p:txBody></p:sp>'
        )

    children: list[str] = []

    # 1. Top 4 KPI cards
    kw, kgap, kx0 = 148, 10, 9
    for idx, (val, lbl, is_red) in enumerate(KPIS):
        x = kx0 + idx * (kw + kgap)
        c = "C00000" if is_red else "111111"
        children.append(rect_xml(mx(x), my(8), kw * sx, 62 * sy, "FFFFFF", "111111", 1.0, rnd=True))
        children.append(rect_xml(mx(x), my(8), kw * sx, 5 * sy, c))
        children.append(txt_xml(mx(x), my(16), kw * sx, 28 * sy, val, round(11.5 * scale, 1), True, c, "ctr"))
        children.append(txt_xml(mx(x), my(46), kw * sx, 20 * sy, lbl, round(7.2 * scale, 1), True, "555555", "ctr"))

    # 2. Section header
    children.append(txt_xml(mx(8), my(80), 400 * sx, 22 * sy, "首批最小集（6 户 57 题）实测占比对比目标", round(8.0 * scale, 1), True, "111111", "l"))
    children.append(txt_xml(mx(410), my(80), 222 * sx, 22 * sy, "竖线=目标基线 · 硬错0/泄题0", round(7.0 * scale, 1), False, "555555", "r"))

    # 3. 6 horizontal target-vs-actual bars
    bx, bw, y0, row_step = 126, 344, 112, 32
    for idx, (lbl, act, tgt, tgt_txt, is_red) in enumerate(RATIOS):
        y = y0 + idx * row_step
        c = "C00000" if is_red else "222222"
        children.append(txt_xml(mx(6), my(y), (bx - 14) * sx, 21 * sy, lbl, round(7.8 * scale, 1), True, "111111", "r"))
        children.append(rect_xml(mx(bx), my(y + 2), bw * sx, 17 * sy, "EBECEF", "CCCCCC", 0.5))
        children.append(rect_xml(mx(bx), my(y + 2), (bw * act / 100.0) * sx, 17 * sy, c))
        # Target vertical marker
        tx = bx + bw * (tgt / 100.0)
        children.append(rect_xml(mx(tx - 1.2), my(y - 1), 2.4 * sx, 23 * sy, "111111"))
        children.append(txt_xml(mx(bx + bw + 8), my(y), 62 * sx, 21 * sy, f"{act:.1f}%", round(7.8 * scale, 1), True, c, "l"))
        children.append(txt_xml(mx(bx + bw + 66), my(y), 96 * sx, 21 * sy, f"({tgt_txt})", round(7.0 * scale, 1), False, "555555", "r"))

    gid = sb._alloc_id()
    sb.shapes.append(
        f'<p:grpSp><p:nvGrpSpPr><p:cNvPr id="{gid}" name="EvalBenchMetricsChart"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        f'<p:grpSpPr><a:xfrm><a:off x="{emu(gx)}" y="{emu(gy)}"/><a:ext cx="{emu(gw)}" cy="{emu(gh)}"/>'
        f'<a:chOff x="{emu(gx)}" y="{emu(gy)}"/><a:chExt cx="{emu(gw)}" cy="{emu(gh)}"/></a:xfrm></p:grpSpPr>'
        f'{"".join(children)}</p:grpSp>'
    )


def main() -> None:
    svg_text = render_svg()
    SVG_OUT.write_text(svg_text, encoding="utf-8")
    edge = pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    if not edge.exists():
        edge = pathlib.Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")
    with tempfile.TemporaryDirectory() as tmp:
        tdir = pathlib.Path(tmp)
        html_p = tdir / "chart.html"
        pdf_p = tdir / "chart.pdf"
        html_p.write_text(
            f"<!doctype html><html><head><meta charset='utf-8'>"
            f"<style>@page{{size:{W}px {H}px;margin:0;}}html,body{{margin:0;padding:0;background:#fff;overflow:hidden;}}"
            f"svg{{display:block;width:{W}px;height:{H}px;}}</style></head><body>{svg_text}</body></html>",
            encoding="utf-8",
        )
        subprocess.run(
            [str(edge), "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf_p}", html_p.as_uri()],
            check=True,
        )
        doc = fitz.open(pdf_p)
        pix = doc[0].get_pixmap(dpi=220)
        pix.save(PNG_OUT)
        doc.close()
        logger.info("Rendered EvalBench metrics chart -> %s (%dx%d)", PNG_OUT.name, pix.width, pix.height)


if __name__ == "__main__":
    main()
