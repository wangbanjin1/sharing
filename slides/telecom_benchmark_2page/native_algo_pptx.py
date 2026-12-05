# -*- coding: utf-8 -*-
"""Draw the 6-step benchmark construction diagram as 100% native editable PowerPoint shapes (<p:grpSp>)."""
from __future__ import annotations

import pathlib
import sys
from typing import Sequence

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "benchmark_insights" / "scripts"))
sys.path.insert(0, str(BASE))

from pptx_engine import SlideBuilder, _para_xml, emu, xml_esc  # noqa: E402
from render_algo_diagram import BOXES, H as SVG_H, W as SVG_W  # noqa: E402

INK = "111111"
BODY = "222222"
RED = "C00000"
HEADER_BG = "F0F0F0"


def _merge_bullet_paragraphs(lines: Sequence[Sequence[tuple[str, str]]]) -> list[list[tuple[str, str]]]:
    """Merge wrapped continuation lines ('  ...') back into single editable PowerPoint bullet paragraphs."""
    paras: list[list[tuple[str, str]]] = []
    for segs in lines:
        if not segs:
            continue
        first_txt, first_style = segs[0]
        if first_txt.startswith("  ") and paras:
            stripped = first_txt.lstrip(" ")
            merged = list(paras[-1])
            if stripped:
                merged.append((stripped, first_style))
            merged.extend(segs[1:])
            paras[-1] = merged
        else:
            paras.append(list(segs))
    return paras


def _rect_xml(
    sid: int, x: float, y: float, w: float, h: float,
    fill: str | None = "FFFFFF", line_color: str | None = INK,
    line_pt: float = 1.2, rounded: bool = True, dashed: bool = False,
) -> str:
    geom = "roundRect" if rounded else "rect"
    av = '<a:avLst><a:gd name="adj" fmla="val 4000"/></a:avLst>' if rounded else "<a:avLst/>"
    fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
    if line_color:
        lw = int(round(line_pt * 12700))
        dash_xml = '<a:prstDash val="dash"/>' if dashed else ""
        ln_xml = f'<a:ln w="{lw}"><a:solidFill><a:srgbClr val="{line_color}"/></a:solidFill>{dash_xml}</a:ln>'
    else:
        ln_xml = "<a:ln><a:noFill/></a:ln>"
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Shape {sid}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
        f'<a:prstGeom prst="{geom}">{av}</a:prstGeom>{fill_xml}{ln_xml}</p:spPr>'
        f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody></p:sp>'
    )


def _textbox_xml(
    sid: int, x: float, y: float, w: float, h: float,
    paragraphs: Sequence[dict], fill: str | None = None,
    line_color: str | None = None, line_pt: float = 0.8,
    pad: tuple[float, float, float, float] = (0.04, 0.02, 0.04, 0.02),
    anchor: str = "t", rounded: bool = False, dashed: bool = False,
) -> str:
    geom = "roundRect" if rounded else "rect"
    av = '<a:avLst><a:gd name="adj" fmla="val 8000"/></a:avLst>' if rounded else "<a:avLst/>"
    fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
    if line_color:
        lw = int(round(line_pt * 12700))
        dash_xml = '<a:prstDash val="dash"/>' if dashed else ""
        ln_xml = f'<a:ln w="{lw}"><a:solidFill><a:srgbClr val="{line_color}"/></a:solidFill>{dash_xml}</a:ln>'
    else:
        ln_xml = "<a:ln><a:noFill/></a:ln>"
    l_in, t_in, r_in, b_in = pad
    p_xmls = "".join(
        _para_xml(
            p["runs"],
            align=p.get("align", "l"),
            line_spc_pct=p.get("line_spc", 114000),
            spc_aft_pt=p.get("spc_aft", 2.0),
        )
        for p in paragraphs
    )
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Text {sid}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
        f'<a:prstGeom prst="{geom}">{av}</a:prstGeom>{fill_xml}{ln_xml}</p:spPr>'
        f'<p:txBody><a:bodyPr wrap="square" lIns="{emu(l_in)}" tIns="{emu(t_in)}" '
        f'rIns="{emu(r_in)}" bIns="{emu(b_in)}" anchor="{anchor}"/>'
        f'<a:lstStyle/>{p_xmls}</p:txBody></p:sp>'
    )


def _line_xml(
    sid: int, x1: float, y1: float, x2: float, y2: float,
    color: str = INK, pt: float = 1.3, arrow: bool = False, dashed: bool = False,
) -> str:
    ox, oy = min(x1, x2), min(y1, y2)
    cx, cy = abs(x2 - x1), abs(y2 - y1)
    attrs = ""
    if x2 < x1:
        attrs += ' flipH="1"'
    if y2 < y1:
        attrs += ' flipV="1"'
    lw = int(round(pt * 12700))
    dash_xml = '<a:prstDash val="dash"/>' if dashed else ""
    arr_xml = '<a:tailEnd type="triangle" w="med" len="med"/>' if arrow else ""
    return (
        f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{sid}" name="Connector {sid}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
        f'<p:spPr><a:xfrm{attrs}><a:off x="{emu(ox)}" y="{emu(oy)}"/><a:ext cx="{emu(cx)}" cy="{emu(cy)}"/></a:xfrm>'
        f'<a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
        f'<a:ln w="{lw}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>{dash_xml}{arr_xml}</a:ln>'
        f'</p:spPr></p:cxnSp>'
    )


def add_native_six_step_diagram(sb: SlideBuilder, gx: float, gy: float, gw: float, gh: float) -> None:
    """Insert the 6-step B&W+Red diagram as a native editable PowerPoint group (<p:grpSp>)."""
    sx = gw / float(SVG_W)
    sy = gh / float(SVG_H)
    scale = min(gw / 7.40, gh / 4.62)

    hdr_pt = round(9.2 * scale, 1)
    body_pt = round(8.2 * scale, 1)
    pill_pt = round(7.4 * scale, 1)
    lbl_pt = round(7.0 * scale, 1)
    stroke_pt = round(1.15 * scale, 2)
    line_pt = round(1.25 * scale, 2)

    def mx(px: float) -> float:
        return gx + px * sx

    def my(py: float) -> float:
        return gy + py * sy

    children: list[str] = []

    # 1. Six step cards (border rect + light-gray header bar + merged editable bullet textbox)
    for _, x, y, w, h, title, lines in BOXES:
        bx, by, bw, bh = mx(x), my(y), w * sx, h * sy
        hdr_h = 44 * sy
        children.append(_rect_xml(sb._alloc_id(), bx, by, bw, bh, fill="FFFFFF", line_color=INK, line_pt=stroke_pt, rounded=True))
        children.append(
            _textbox_xml(
                sb._alloc_id(), bx, by, bw, hdr_h,
                [{"runs": [(title, hdr_pt, True, INK)], "spc_aft": 0.0, "line_spc": 105000}],
                fill=HEADER_BG, line_color=INK, line_pt=stroke_pt,
                pad=(0.06 * scale, 0.01, 0.04 * scale, 0.01), anchor="ctr", rounded=False,
            )
        )
        sb._record_text(title)
        merged = _merge_bullet_paragraphs(lines)
        para_dicts = []
        spc = 2.6 * scale if len(merged) <= 4 else 1.8 * scale
        for segs in merged:
            runs = []
            for txt, style in segs:
                sb._record_text(txt)
                if style == "r":
                    runs.append((txt, body_pt, True, RED))
                elif style == "b":
                    runs.append((txt, body_pt, True, INK))
                else:
                    runs.append((txt, body_pt, False, BODY))
            para_dicts.append({"runs": runs, "spc_aft": spc, "line_spc": 115000})
        children.append(
            _textbox_xml(
                sb._alloc_id(), bx + 0.02, by + hdr_h + 0.02, bw - 0.04, bh - hdr_h - 0.04,
                para_dicts, fill=None, line_color=None,
                pad=(0.05 * scale, 0.03 * scale, 0.04 * scale, 0.02 * scale), anchor="t",
            )
        )

    # 2. Row 1 arrows (① -> ② -> ③)
    for x1, x2, lbl in [(388, 431, "分层"), (807, 850, "配额")]:
        children.append(_line_xml(sb._alloc_id(), mx(x1), my(168), mx(x2), my(168), pt=line_pt, arrow=True))
        children.append(
            _textbox_xml(
                sb._alloc_id(), mx(x1 - 2), my(138), (x2 - x1 + 4) * sx, 24 * sy,
                [{"runs": [(lbl, lbl_pt, True, INK)], "align": "ctr", "spc_aft": 0.0}],
                pad=(0.0, 0.0, 0.0, 0.0), anchor="ctr",
            )
        )

    # 3. Row 1 -> Row 2 orthogonal elbow (③ bottom -> left -> ④ top) + pill label
    children.append(_line_xml(sb._alloc_id(), mx(1039), my(324), mx(1039), my(355), pt=line_pt))
    children.append(_line_xml(sb._alloc_id(), mx(1039), my(355), mx(201), my(355), pt=line_pt))
    children.append(_line_xml(sb._alloc_id(), mx(201), my(355), mx(201), my(385), pt=line_pt, arrow=True))
    children.append(
        _textbox_xml(
            sb._alloc_id(), mx(520), my(339), 200 * sx, 32 * sy,
            [{"runs": [("考题清单与交互配置", pill_pt, True, INK)], "align": "ctr", "spc_aft": 0.0}],
            fill="FFFFFF", line_color=INK, line_pt=0.8 * scale,
            pad=(0.02, 0.0, 0.02, 0.0), anchor="ctr", rounded=True,
        )
    )

    # 4. Row 2 arrows (④ -> ⑤ -> ⑥)
    for x1, x2, lbl in [(388, 431, "真值"), (807, 850, "载体")]:
        children.append(_line_xml(sb._alloc_id(), mx(x1), my(544), mx(x2), my(544), pt=line_pt, arrow=True))
        children.append(
            _textbox_xml(
                sb._alloc_id(), mx(x1 - 2), my(514), (x2 - x1 + 4) * sx, 24 * sy,
                [{"runs": [(lbl, lbl_pt, True, INK)], "align": "ctr", "spc_aft": 0.0}],
                pad=(0.0, 0.0, 0.0, 0.0), anchor="ctr",
            )
        )

    # 5. Bottom dashed QC feedback loop (⑥ bottom -> ⑤ bottom) + pill label
    children.append(_line_xml(sb._alloc_id(), mx(1039), my(702), mx(1039), my(736), pt=line_pt, dashed=True))
    children.append(_line_xml(sb._alloc_id(), mx(1039), my(736), mx(620), my(736), pt=line_pt, dashed=True))
    children.append(_line_xml(sb._alloc_id(), mx(620), my(736), mx(620), my(704), pt=line_pt, arrow=True, dashed=True))
    children.append(
        _textbox_xml(
            sb._alloc_id(), mx(640), my(719), 380 * sx, 34 * sy,
            [{
                "runs": [
                    ("不通过回环：", pill_pt, True, RED),
                    ("错题单独重写 / 缺口维度定向补齐", pill_pt, True, INK),
                ],
                "align": "ctr",
                "spc_aft": 0.0,
            }],
            fill="FFFFFF", line_color=INK, line_pt=0.8 * scale,
            pad=(0.02, 0.0, 0.02, 0.0), anchor="ctr", rounded=True, dashed=True,
        )
    )

    grp_id = sb._alloc_id()
    grp_xml = (
        f'<p:grpSp><p:nvGrpSpPr><p:cNvPr id="{grp_id}" name="SixStepAlgoDiagram"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        f'<p:grpSpPr><a:xfrm>'
        f'<a:off x="{emu(gx)}" y="{emu(gy)}"/><a:ext cx="{emu(gw)}" cy="{emu(gh)}"/>'
        f'<a:chOff x="{emu(gx)}" y="{emu(gy)}"/><a:chExt cx="{emu(gw)}" cy="{emu(gh)}"/>'
        f'</a:xfrm></p:grpSpPr>{"".join(children)}</p:grpSp>'
    )
    sb.shapes.append(grp_xml)
