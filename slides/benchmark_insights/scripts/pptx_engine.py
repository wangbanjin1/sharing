# -*- coding: utf-8 -*-
"""纯 Python 原生 OOXML PPTX 生成引擎（16:9 宽屏，支持原生文本框、表格、卡片、KPI 与高清图表）。"""
from __future__ import annotations

import logging
import pathlib
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from typing import Sequence
from xml.sax.saxutils import escape as xml_esc

from PIL import Image

logger = logging.getLogger(__name__)

EMU_PER_INCH = 914400
SLIDE_W_IN = 13.333333
SLIDE_H_IN = 7.5
SLIDE_W_EMU = 12192000
SLIDE_H_EMU = 6858000

# 统一配色方案（深海蓝 + 浅灰白高对比技术汇报风）
NAVY = "1B365D"
NAVY_DARK = "122643"
BLUE = "2B6CB0"
SKY = "3182CE"
TEAL = "0F766E"
AMBER = "B45309"
CORAL = "C53030"
PURPLE = "553C9A"
INK = "1F2937"
SLATE = "4A5568"
MUTED = "64748B"
BORDER = "CBD5E1"
BG_PAGE = "F8FAFC"
BG_CARD = "FFFFFF"
BG_SOFT = "EFF4F9"
BG_TINT_BLUE = "EBF5FF"
BG_TINT_TEAL = "E6F6F4"
BG_TINT_AMBER = "FEF7EC"
BG_TINT_RED = "FDF2F2"

FONT_EA = "Microsoft YaHei"
FONT_LATIN = "Segoe UI"


def emu(inches: float) -> int:
    return int(round(inches * EMU_PER_INCH))


def pt_to_hundredths(pt: float) -> int:
    return int(round(pt * 100))


def _run_xml(text: str, size_pt: float = 11.0, bold: bool = False, color: str = INK) -> str:
    b_attr = ' b="1"' if bold else ' b="0"'
    return (
        f'<a:r><a:rPr lang="zh-CN" sz="{pt_to_hundredths(size_pt)}"{b_attr} dirty="0">'
        f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
        f'<a:latin typeface="{FONT_LATIN}"/><a:ea typeface="{FONT_EA}"/><a:cs typeface="{FONT_LATIN}"/>'
        f'</a:rPr><a:t>{xml_esc(text)}</a:t></a:r>'
    )


def _para_xml(
    runs: Sequence[tuple[str, float, bool, str]],
    align: str = "l",
    line_spc_pct: int = 120000,
    spc_aft_pt: float = 3.5,
) -> str:
    run_xml = "".join(_run_xml(t, sz, b, col) for t, sz, b, col in runs)
    aft = int(round(spc_aft_pt * 100))
    return (
        f'<a:p><a:pPr algn="{align}">'
        f'<a:lnSpc><a:spcPct val="{line_spc_pct}"/></a:lnSpc>'
        f'<a:spcAft><a:spcPts val="{aft}"/></a:spcAft>'
        f'</a:pPr>{run_xml}</a:p>'
    )


@dataclass
class SlideBuilder:
    slide_idx: int
    bg_color: str = BG_PAGE
    shapes: list[str] = field(default_factory=list)
    images: list[tuple[str, pathlib.Path]] = field(default_factory=list)
    texts: list[str] = field(default_factory=list)
    _next_id: int = 2

    def _alloc_id(self) -> int:
        sid = self._next_id
        self._next_id += 1
        return sid

    def _record_text(self, s: str) -> None:
        if s:
            self.texts.append(s)

    def add_rect(
        self,
        x: float, y: float, w: float, h: float,
        fill: str | None = None,
        line_color: str | None = None,
        line_pt: float = 1.0,
        rounded: bool = False,
    ) -> None:
        sid = self._alloc_id()
        geom = "roundRect" if rounded else "rect"
        av = '<a:avLst><a:gd name="adj" fmla="val 4500"/></a:avLst>' if rounded else "<a:avLst/>"
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
        if line_color:
            lw = int(round(line_pt * 12700))
            ln_xml = f'<a:ln w="{lw}"><a:solidFill><a:srgbClr val="{line_color}"/></a:solidFill></a:ln>'
        else:
            ln_xml = "<a:ln><a:noFill/></a:ln>"
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Rect {sid}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{geom}">{av}</a:prstGeom>{fill_xml}{ln_xml}</p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody></p:sp>'
        )

    def add_textbox(
        self,
        x: float, y: float, w: float, h: float,
        paragraphs: Sequence[dict],
        fill: str | None = None,
        line_color: str | None = None,
        line_pt: float = 0.75,
        pad: tuple[float, float, float, float] = (0.08, 0.05, 0.08, 0.05),
        anchor: str = "t",
        rounded: bool = False,
    ) -> None:
        sid = self._alloc_id()
        geom = "roundRect" if rounded else "rect"
        av = '<a:avLst><a:gd name="adj" fmla="val 4500"/></a:avLst>' if rounded else "<a:avLst/>"
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
        if line_color:
            lw = int(round(line_pt * 12700))
            ln_xml = f'<a:ln w="{lw}"><a:solidFill><a:srgbClr val="{line_color}"/></a:solidFill></a:ln>'
        else:
            ln_xml = "<a:ln><a:noFill/></a:ln>"
        l_in, t_in, r_in, b_in = pad
        p_xmls = []
        for p in paragraphs:
            runs = p["runs"]
            for t, *_ in runs:
                self._record_text(t)
            p_xmls.append(
                _para_xml(
                    runs,
                    align=p.get("align", "l"),
                    line_spc_pct=p.get("line_spc", 118000),
                    spc_aft_pt=p.get("spc_aft", 3.0),
                )
            )
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Text {sid}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{geom}">{av}</a:prstGeom>{fill_xml}{ln_xml}</p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="{emu(l_in)}" tIns="{emu(t_in)}" '
            f'rIns="{emu(r_in)}" bIns="{emu(b_in)}" anchor="{anchor}"/>'
            f'<a:lstStyle/>{"".join(p_xmls)}</p:txBody></p:sp>'
        )

    def add_card(
        self,
        x: float, y: float, w: float, h: float,
        title: str,
        bullets: Sequence[str | tuple[str, str]],
        accent: str = NAVY,
        bg: str = BG_CARD,
        title_pt: float = 12.0,
        body_pt: float = 10.2,
        spc_aft: float = 4.0,
    ) -> None:
        self.add_rect(x, y, w, h, fill=bg, line_color=BORDER, line_pt=0.8, rounded=True)
        self.add_rect(x, y, w, 0.06, fill=accent)
        paras = [{"runs": [(title, title_pt, True, accent)], "spc_aft": 5.0, "line_spc": 115000}]
        for item in bullets:
            if isinstance(item, tuple):
                lead, rest = item
                paras.append({
                    "runs": [
                        ("▪ ", body_pt, True, accent),
                        (lead, body_pt, True, INK),
                        (rest, body_pt, False, SLATE),
                    ],
                    "spc_aft": spc_aft,
                    "line_spc": 118000,
                })
            else:
                paras.append({
                    "runs": [("▪ ", body_pt, True, accent), (item, body_pt, False, INK)],
                    "spc_aft": spc_aft,
                    "line_spc": 118000,
                })
        self.add_textbox(x + 0.08, y + 0.12, w - 0.16, h - 0.18, paras, pad=(0.06, 0.04, 0.06, 0.04))

    def add_kpi(
        self,
        x: float, y: float, w: float, h: float,
        value: str, label: str, sub: str, accent: str = BLUE, bg: str = BG_CARD,
    ) -> None:
        self.add_rect(x, y, w, h, fill=bg, line_color=BORDER, line_pt=0.8, rounded=True)
        self.add_rect(x, y + 0.08, 0.07, h - 0.16, fill=accent)
        paras = [
            {"runs": [(value, 22.0, True, accent)], "spc_aft": 2.0, "line_spc": 105000},
            {"runs": [(label, 11.0, True, NAVY)], "spc_aft": 2.0, "line_spc": 112000},
            {"runs": [(sub, 9.2, False, MUTED)], "spc_aft": 0.0, "line_spc": 114000},
        ]
        self.add_textbox(x + 0.14, y + 0.08, w - 0.2, h - 0.14, paras, pad=(0.04, 0.02, 0.04, 0.02))

    def add_table(
        self,
        x: float, y: float, w: float, h: float,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
        col_ratios: Sequence[float],
        font_pt: float = 9.2,
        header_bg: str = NAVY,
    ) -> None:
        sid = self._alloc_id()
        total_r = sum(col_ratios)
        col_emus = [int(round(emu(w) * (r / total_r))) for r in col_ratios]
        # Adjust last column for exact sum
        col_emus[-1] += emu(w) - sum(col_emus)
        grid_xml = "".join(f'<a:gridCol w="{cw}"/>' for cw in col_emus)

        n_rows = len(rows) + 1
        hdr_h = int(emu(h) * 0.14) if n_rows <= 6 else int(emu(h) * 0.10)
        hdr_h = max(emu(0.32), min(emu(0.46), hdr_h))
        body_h = max(emu(0.28), int((emu(h) - hdr_h) / max(1, len(rows))))

        def cell_xml(text: str, bg: str, color: str, bold: bool, sz: float, align: str = "l") -> str:
            self._record_text(text)
            lines = text.split("\n")
            p_xml = "".join(
                _para_xml([(ln, sz, bold, color)], align=align, line_spc_pct=112000, spc_aft_pt=1.5)
                for ln in lines
            )
            bdr = (
                '<a:lnL w="6350"><a:solidFill><a:srgbClr val="D8E0EA"/></a:solidFill></a:lnL>'
                '<a:lnR w="6350"><a:solidFill><a:srgbClr val="D8E0EA"/></a:solidFill></a:lnR>'
                '<a:lnT w="6350"><a:solidFill><a:srgbClr val="D8E0EA"/></a:solidFill></a:lnT>'
                '<a:lnB w="9525"><a:solidFill><a:srgbClr val="CBD5E1"/></a:solidFill></a:lnB>'
            )
            return (
                f'<a:tc><a:txBody><a:bodyPr wrap="square" anchor="ctr"/>'
                f'<a:lstStyle/>{p_xml}</a:txBody>'
                f'<a:tcPr marL="68580" marR="68580" marT="40000" marB="40000" anchor="ctr">'
                f'{bdr}<a:solidFill><a:srgbClr val="{bg}"/></a:solidFill></a:tcPr></a:tc>'
            )

        tr_xmls = []
        hdr_cells = "".join(cell_xml(hd, header_bg, "FFFFFF", True, font_pt + 0.3, "l") for hd in headers)
        tr_xmls.append(f'<a:tr h="{hdr_h}">{hdr_cells}</a:tr>')
        for ridx, row in enumerate(rows):
            rbg = "FFFFFF" if ridx % 2 == 0 else "F4F7FB"
            rcells = "".join(
                cell_xml(val, rbg, NAVY if cidx == 0 else INK, cidx == 0, font_pt, "l")
                for cidx, val in enumerate(row)
            )
            tr_xmls.append(f'<a:tr h="{body_h}">{rcells}</a:tr>')

        self.shapes.append(
            f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{sid}" name="Table {sid}"/>'
            f'<p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></p:xfrm>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
            f'<a:tbl><a:tblPr firstRow="1" bandRow="1"/><a:tblGrid>{grid_xml}</a:tblGrid>'
            f'{"".join(tr_xmls)}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>'
        )

    def add_image(self, x: float, y: float, w: float, h: float, img_path: pathlib.Path) -> None:
        sid = self._alloc_id()
        rid = f"rId{len(self.images) + 2}"
        self.images.append((rid, img_path))
        with Image.open(img_path) as im:
            iw, ih = im.size
        aspect = iw / ih
        box_aspect = w / h
        if aspect > box_aspect:
            dw = w
            dh = w / aspect
            dx = x
            dy = y + (h - dh) / 2.0
        else:
            dh = h
            dw = h * aspect
            dx = x + (w - dw) / 2.0
            dy = y
        self.shapes.append(
            f'<p:pic><p:nvPicPr><p:cNvPr id="{sid}" name="Img {sid}" descr="{xml_esc(img_path.name)}"/>'
            f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr><a:xfrm><a:off x="{emu(dx)}" y="{emu(dy)}"/><a:ext cx="{emu(dw)}" cy="{emu(dh)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            f'<a:ln w="9525"><a:solidFill><a:srgbClr val="DCE3EC"/></a:solidFill></a:ln></p:spPr></p:pic>'
        )

    def to_xml(self) -> str:
        bg_xml = f'<p:bg><p:bgPr><a:solidFill><a:srgbClr val="{self.bg_color}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            f'<p:cSld>{bg_xml}<p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
            '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            f'{"".join(self.shapes)}</p:spTree></p:cSld>'
            '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
        )


class DeckBuilder:
    def __init__(self, template_pptx: pathlib.Path) -> None:
        self.template_pptx = template_pptx
        self.slides: list[SlideBuilder] = []

    def new_slide(self, bg_color: str = BG_PAGE) -> SlideBuilder:
        sb = SlideBuilder(slide_idx=len(self.slides) + 1, bg_color=bg_color)
        self.slides.append(sb)
        return sb

    def add_cover(self, title: str, subtitle: str, bullets: Sequence[str], meta: str) -> SlideBuilder:
        s = self.new_slide(bg_color="FFFFFF")
        s.add_rect(0, 0, 4.35, 7.5, fill=NAVY_DARK)
        s.add_rect(4.35, 0, 0.12, 7.5, fill=BLUE)
        s.add_rect(4.47, 0, 8.86, 0.12, fill=NAVY)
        # Left branding panel
        s.add_textbox(0.45, 0.9, 3.5, 1.0, [
            {"runs": [("BENCHMARK INSIGHTS", 12.0, True, "93C5FD")], "spc_aft": 6.0},
            {"runs": [("意图 · 记忆 · 混合自进化", 18.0, True, "FFFFFF")], "spc_aft": 4.0},
        ])
        s.add_rect(0.45, 2.05, 1.2, 0.05, fill="38BDF8")
        left_paras = []
        for b in bullets:
            left_paras.append({
                "runs": [("▸ ", 11.5, True, "38BDF8"), (b, 11.5, False, "E2E8F0")],
                "spc_aft": 10.0, "line_spc": 130000,
            })
        s.add_textbox(0.45, 2.4, 3.55, 4.2, left_paras)
        # Right main title
        s.add_textbox(4.95, 1.45, 7.85, 2.4, [
            {"runs": [(title, 30.0, True, NAVY)], "spc_aft": 14.0, "line_spc": 118000},
            {"runs": [(subtitle, 15.0, False, SLATE)], "spc_aft": 6.0, "line_spc": 130000},
        ])
        s.add_rect(4.95, 4.35, 7.6, 0.03, fill=BORDER)
        # 4 quick stat pills
        stats = [
            ("11+", "对话基准全表", "语料与源码实测", BLUE),
            ("7 篇", "记忆论文矩阵", "11 维对比 + 认知补充", TEAL),
            ("15 份", "Excalidraw 笔记", "11 记忆 + 4 混合自进化", NAVY),
            ("37 张", "原论文高清图", "架构图 + 公式卡直出", PURPLE),
        ]
        for idx, (val, lab, sub, col) in enumerate(stats):
            s.add_kpi(4.95 + idx * 1.94, 4.65, 1.82, 1.45, val, lab, sub, accent=col, bg=BG_PAGE)
        s.add_textbox(4.95, 6.55, 7.8, 0.5, [
            {"runs": [(meta, 10.0, False, MUTED)]}
        ])
        return s

    def add_section_divider(
        self, part_label: str, title: str, subtitle: str, preview_items: Sequence[tuple[str, str]],
    ) -> SlideBuilder:
        s = self.new_slide(bg_color=NAVY_DARK)
        s.add_rect(0, 0, 13.333, 0.14, fill=SKY)
        s.add_textbox(0.75, 0.85, 11.8, 1.8, [
            {"runs": [(part_label, 14.0, True, "7DD3FC")], "spc_aft": 8.0},
            {"runs": [(title, 30.0, True, "FFFFFF")], "spc_aft": 10.0, "line_spc": 115000},
            {"runs": [(subtitle, 13.5, False, "CBD5E1")], "spc_aft": 4.0, "line_spc": 125000},
        ])
        s.add_rect(0.75, 2.95, 11.8, 0.03, fill="334E7B")
        n = len(preview_items)
        gap = 0.22
        cw = (11.8 - gap * (n - 1)) / n
        for idx, (pt, pd) in enumerate(preview_items):
            cx = 0.75 + idx * (cw + gap)
            s.add_rect(cx, 3.35, cw, 2.95, fill="1E3A66", line_color="3B5C8E", line_pt=1.0, rounded=True)
            s.add_rect(cx, 3.35, cw, 0.08, fill="38BDF8")
            s.add_textbox(cx + 0.15, 3.58, cw - 0.3, 2.55, [
                {"runs": [(f"0{idx+1}", 18.0, True, "7DD3FC")], "spc_aft": 6.0},
                {"runs": [(pt, 13.5, True, "FFFFFF")], "spc_aft": 8.0, "line_spc": 118000},
                {"runs": [(pd, 10.5, False, "CBD5E1")], "spc_aft": 2.0, "line_spc": 125000},
            ])
        return s

    def add_content_slide(
        self, section_tag: str, title: str, takeaway: str,
    ) -> SlideBuilder:
        s = self.new_slide(bg_color=BG_PAGE)
        # Top thin accent stripe
        s.add_rect(0, 0, 13.333, 0.09, fill=NAVY)
        # White header band
        s.add_rect(0, 0.09, 13.333, 0.92, fill="FFFFFF", line_color="E2E8F0", line_pt=0.6)
        # Section tag pill
        s.add_rect(0.45, 0.22, 2.55, 0.28, fill=BG_TINT_BLUE, line_color="BFDBFE", line_pt=0.6, rounded=True)
        s.add_textbox(0.45, 0.22, 2.55, 0.28, [
            {"runs": [(section_tag, 9.0, True, BLUE)], "align": "ctr", "spc_aft": 0.0}
        ], anchor="ctr", pad=(0.04, 0.01, 0.04, 0.01))
        # Slide title
        s.add_textbox(0.45, 0.52, 12.4, 0.44, [
            {"runs": [(title, 18.5, True, NAVY)], "spc_aft": 0.0}
        ], anchor="ctr", pad=(0.02, 0.0, 0.02, 0.0))
        # Bottom takeaway bar
        s.add_rect(0.45, 6.72, 11.4, 0.48, fill=BG_SOFT, line_color=BORDER, line_pt=0.6, rounded=True)
        s.add_rect(0.45, 6.72, 0.08, 0.48, fill=TEAL)
        s.add_textbox(0.58, 6.74, 11.2, 0.44, [
            {"runs": [("核心要点：", 9.8, True, TEAL), (takeaway, 9.8, False, NAVY)], "spc_aft": 0.0}
        ], anchor="ctr", pad=(0.04, 0.02, 0.04, 0.02))
        return s

    def finalize_footers(self) -> None:
        total = len(self.slides)
        for idx, s in enumerate(self.slides, start=1):
            if idx == 1:
                continue
            fg = "94A3B8" if s.bg_color == NAVY_DARK else MUTED
            s.add_textbox(11.95, 6.78, 0.95, 0.36, [
                {"runs": [(f"{idx:02d} / {total:02d}", 9.5, True, fg)], "align": "r", "spc_aft": 0.0}
            ], anchor="ctr", pad=(0.02, 0.0, 0.02, 0.0))

    def collect_all_text(self) -> str:
        return "\n".join("\n".join(s.texts) for s in self.slides)

    def save(self, out_path: pathlib.Path) -> None:
        self.finalize_footers()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        # Collect unique media files
        media_map: dict[pathlib.Path, str] = {}
        media_counter = 1
        for s in self.slides:
            for _, p in s.images:
                if p not in media_map:
                    media_map[p] = f"image{media_counter}{p.suffix.lower()}"
                    media_counter += 1

        with zipfile.ZipFile(self.template_pptx, "r") as zin, zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zout:
            # Copy clean boilerplate parts
            skip_prefixes = ("ppt/slides/", "ppt/media/", "ppt/embeddings/", "ppt/printerSettings/", "ppt/thumbnail")
            skip_exact = {"[Content_Types].xml", "ppt/presentation.xml", "ppt/_rels/presentation.xml.rels"}
            for item in zin.infolist():
                name = item.filename
                if name in skip_exact or name.startswith(skip_prefixes):
                    continue
                zout.writestr(name, zin.read(name))

            # Write media
            for src_path, mname in media_map.items():
                zout.write(src_path, f"ppt/media/{mname}")

            # Write slides & rels
            sld_id_entries = []
            pres_rel_entries = [
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>',
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/presProps" Target="presProps.xml"/>',
                '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/viewProps" Target="viewProps.xml"/>',
                '<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>',
                '<Relationship Id="rId5" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/tableStyles" Target="tableStyles.xml"/>',
            ]
            ct_overrides = [
                '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>',
                '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>',
                '<Override PartName="/ppt/presProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presProps+xml"/>',
                '<Override PartName="/ppt/viewProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.viewProps+xml"/>',
                '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
                '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>',
                '<Override PartName="/ppt/tableStyles.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.tableStyles+xml"/>',
                '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
            ]
            for li in range(1, 12):
                ct_overrides.append(
                    f'<Override PartName="/ppt/slideLayouts/slideLayout{li}.xml" '
                    f'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
                )

            for idx, sb in enumerate(self.slides, start=1):
                rid = f"rId{idx + 5}"
                sld_id_entries.append(f'<p:sldId id="{255 + idx}" r:id="{rid}"/>')
                pres_rel_entries.append(
                    f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{idx}.xml"/>'
                )
                ct_overrides.append(
                    f'<Override PartName="/ppt/slides/slide{idx}.xml" '
                    f'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
                )
                zout.writestr(f"ppt/slides/slide{idx}.xml", sb.to_xml().encode("utf-8"))

                srels = [
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout7.xml"/>'
                ]
                for img_rid, src_path in sb.images:
                    srels.append(
                        f'<Relationship Id="{img_rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{media_map[src_path]}"/>'
                    )
                srel_xml = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    f'{"".join(srels)}</Relationships>'
                )
                zout.writestr(f"ppt/slides/_rels/slide{idx}.xml.rels", srel_xml.encode("utf-8"))

            pres_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
                'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" saveSubsetFonts="1" autoCompressPictures="0">'
                '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
                f'<p:sldIdLst>{"".join(sld_id_entries)}</p:sldIdLst>'
                f'<p:sldSz cx="{SLIDE_W_EMU}" cy="{SLIDE_H_EMU}" type="screen16x9"/>'
                '<p:notesSz cx="6858000" cy="9144000"/></p:presentation>'
            )
            zout.writestr("ppt/presentation.xml", pres_xml.encode("utf-8"))

            prels_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                f'{"".join(pres_rel_entries)}</Relationships>'
            )
            zout.writestr("ppt/_rels/presentation.xml.rels", prels_xml.encode("utf-8"))

            ct_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Default Extension="png" ContentType="image/png"/>'
                '<Default Extension="jpg" ContentType="image/jpeg"/>'
                '<Default Extension="jpeg" ContentType="image/jpeg"/>'
                f'{"".join(ct_overrides)}</Types>'
            )
            zout.writestr("[Content_Types].xml", ct_xml.encode("utf-8"))

        # Validate every XML inside the produced PPTX
        with zipfile.ZipFile(out_path, "r") as zchk:
            for name in zchk.namelist():
                if name.endswith(".xml") or name.endswith(".rels"):
                    ET.fromstring(zchk.read(name))
        logger.info("Saved & XML-verified PPTX: %s (%d slides, %d bytes)", out_path, len(self.slides), out_path.stat().st_size)
