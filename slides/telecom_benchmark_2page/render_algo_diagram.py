# -*- coding: utf-8 -*-
"""Generate the black-and-white 6-step benchmark construction diagram with restrained Huawei-red key highlights (.drawio.svg + high-res .png)."""
from __future__ import annotations

import html
import logging
import pathlib
import subprocess
import tempfile

import pymupdf as fitz

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE = pathlib.Path(__file__).resolve().parent
REPO = BASE.parent.parent
SVG_OUT = REPO / "slides" / "excalidraw_notes" / "drawio" / "telecom_benchmark_construction_algo.drawio.svg"
PNG_OUT = BASE / "construction_algo_diagram.png"

W, H = 1240, 764
INK = "#111111"
BODY = "#222222"
RED = "#C00000"
HEADER_BG = "#F0F0F0"
FONT = "Microsoft YaHei, PingFang SC, Arial, sans-serif"

# Each segment: (text, style) where style in {"n": normal, "b": black-bold, "r": red-bold}
BOXES = [
    (
        "s1", 14, 12, 374, 312,
        "① 画像增强 · 活跃度分层",
        [
            [("• 按历史活跃度分", "n"), ("低 / 中 / 高三档", "b")],
            [("• 结合", "n"), ("可扩展画像库", "r"), ("，补全职业、", "n")],
            [("  套餐、主性格与", "n"), ("基站↔场所关联", "r")],
            [("• 划分 Dev / Eval / Held-out 分区", "n")],
            [("• 按配置比例抽样活跃用户，用于", "n")],
            [("  对比", "n"), ("记忆积累前后的效果增益", "r")],
        ],
    ),
    (
        "s2", 433, 12, 374, 312,
        "② 维度配额拆解",
        [
            [("• 按活跃度分档分配单用户题量预算", "n")],
            [("• ", "n"), ("最大余额法", "r"), ("均摊常规评测维度配额", "n")],
            [("  （形成/演进、情景/语义/程序、", "n")],
            [("  要素/语用/多轮；", "n"), ("检索全题留痕", "b"), ("）", "n")],
            [("• 各维度按配置比例拆分", "n"), ("正反例考题", "r")],
            [("• 对比验证用户追加", "n"), ("阶段对照留出题", "b")],
        ],
    ),
    (
        "s3", 852, 12, 374, 312,
        "③ 反向派题 + 白名单装配",
        [
            [("• ", "n"), ("先定考题", "r"), ("：按用户均衡打散分配，", "n")],
            [("  ", "n"), ("同一用户同类考题不超过 1 道", "b")],
            [("• ", "n"), ("白名单约束配对", "r"), (" 21 种交互模式与", "n")],
            [("  用户主沟通性格（低频优先防错配）", "n")],
            [("• 按需叠加", "n"), ("复合考察", "b"), ("与", "n"), ("可控错别字", "b")],
            [("• 按配置兼顾", "n"), ("口语与 3GPP 半结构化", "r")],
        ],
    ),
    (
        "s4", 14, 386, 374, 316,
        "④ 构造记忆蓝图与真值快照",
        [
            [("• 按需配置常用/临时/切换/冷启动", "n")],
            [("  应用及个性化表达，", "n"), ("规则引擎算规格", "r")],
            [("• 配有效/待作废程序经验与禁用边界", "n")],
            [("• 生成带 ", "n"), ("[t_valid, t_invalid)", "b"), (" 的", "n")],
            [("  ", "n"), ("语义记忆（含周期）与程序演化链", "r")],
            [("• 按用户激活的", "n"), ("演进节点", "r"), ("（阶段一/临时", "n")],
            [("  期内/回退/切换/期末）切片出快照", "n")],
        ],
    ),
    (
        "s5", 433, 386, 374, 316,
        "⑤ 倒推三类载体 + 情景记忆",
        [
            [("• ", "n"), ("按频次梯度", "r"), ("模拟“陌生 → 熟悉”演进", "n")],
            [("• 按时间穿插有效演化事件与干扰项", "n")],
            [("  （短时偶发单据 / 纯咨询对话）", "n")],
            [("• 落地：", "n"), ("网元单据 · 对话 · 半结构化", "r")],
            [("  （单据含", "n"), ("运行起止与延迟上报时间", "r"), ("）", "n")],
            [("• 有效事件按实际运行时间归档生成", "n")],
            [("  ", "n"), ("情景记忆快照", "r"), ("，接收流按到达推送", "n")],
        ],
    ),
    (
        "s6", 852, 386, 374, 316,
        "⑥ 规则硬检 + 反向一致性核验",
        [
            [("• ", "n"), ("确定性硬检", "r"), ("：时间因果、单据占比、", "n")],
            [("  基站场所隔离、噪声不误入长期偏好", "n")],
            [("• 校验 MOS/3GPP 合规与零真值泄露", "n")],
            [("• ", "n"), ("异构反向核验", "r"), ("：屏蔽真值底稿，仅", "n")],
            [("  读「单据+对话」反推记忆快照，验", "n")],
            [("  证", "n"), ("可推导性", "r"), ("与", "n"), ("完整性无逻辑矛盾", "r")],
            [("→ 全量通过后输出双视角标准评测集", "b")],
        ],
    ),
]


def _seg_html(text: str, style: str) -> str:
    esc = html.escape(text)
    if style == "r":
        return f'<font color="{RED}"><b>{esc}</b></font>'
    if style == "b":
        return f"<b>{esc}</b>"
    return esc


def _seg_tspan(text: str, style: str) -> str:
    esc = html.escape(text)
    if style == "r":
        return f'<tspan fill="{RED}" font-weight="700">{esc}</tspan>'
    if style == "b":
        return f'<tspan fill="{INK}" font-weight="700">{esc}</tspan>'
    return f'<tspan fill="{BODY}" font-weight="400">{esc}</tspan>'


def build_mxfile_xml() -> str:
    cells: list[str] = ['<mxCell id="0" />', '<mxCell id="1" parent="0" />']
    for bid, x, y, w, h, title, lines in BOXES:
        cells.append(
            f'<mxCell id="{bid}" value="" style="rounded=1;whiteSpace=wrap;html=1;'
            f'fillColor=#FFFFFF;strokeColor={INK};strokeWidth=2.2;arcSize=4;" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry" /></mxCell>'
        )
        cells.append(
            f'<mxCell id="{bid}_h" value="{html.escape(title)}" style="rounded=1;whiteSpace=wrap;html=1;'
            f'fillColor={HEADER_BG};strokeColor={INK};strokeWidth=2.0;fontColor={INK};fontStyle=1;'
            f'fontSize=17;fontFamily=Microsoft YaHei;align=left;spacingLeft=12;arcSize=6;" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="44" as="geometry" /></mxCell>'
        )
        html_lines = ["".join(_seg_html(t, s) for t, s in segs) for segs in lines]
        body_val = html.escape("<br/>".join(html_lines))
        cells.append(
            f'<mxCell id="{bid}_b" value="{body_val}" style="text;html=1;align=left;verticalAlign=top;'
            f'whiteSpace=wrap;rounded=0;fontSize=15;fontFamily=Microsoft YaHei;fontColor={BODY};'
            f'spacingLeft=12;spacingRight=8;spacingTop=8;" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y + 48}" width="{w}" height="{h - 52}" as="geometry" /></mxCell>'
        )
    edges = [
        ("e12", "s1", "s2", "分层", ""),
        ("e23", "s2", "s3", "配额", ""),
        ("e34", "s3", "s4", "考题清单与交互配置", ""),
        ("e45", "s4", "s5", "真值", ""),
        ("e56", "s5", "s6", "载体", ""),
        ("eloop", "s6", "s5", "不通过回环：错题单独重写 / 缺口维度定向补齐", "dashed=1;dashPattern=7 5;"),
    ]
    for eid, src, dst, lbl, extra in edges:
        cells.append(
            f'<mxCell id="{eid}" value="{html.escape(lbl)}" style="edgeStyle=orthogonalEdgeStyle;rounded=0;'
            f'strokeColor={INK};strokeWidth=2.2;endArrow=classic;fontSize=13;fontFamily=Microsoft YaHei;'
            f'fontColor={INK};fontStyle=1;{extra}" edge="1" parent="1" source="{src}" target="{dst}">'
            f'<mxGeometry relative="1" as="geometry" /></mxCell>'
        )
    return (
        '<mxfile host="Antigravity" modified="2026-12-05T11:26:00Z" version="24.0.0">'
        '<diagram id="telecom-bench-algo-bw" name="六步核心构造算法">'
        f'<mxGraphModel dx="{W}" dy="{H}" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" '
        f'arrows="1" fold="1" page="1" pageScale="1" pageWidth="{W}" pageHeight="{H}" math="0" shadow="0">'
        f'<root>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>'
    )


def render_svg() -> str:
    mx_attr = html.escape(build_mxfile_xml(), quote=True)
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{W}px" height="{H}px" '
        f'viewBox="0 0 {W} {H}" style="background:#ffffff;" content="{mx_attr}">',
        "<defs>",
        f'<marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="{INK}"/></marker>',
        "</defs>",
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>',
    ]

    for bid, x, y, w, h, title, lines in BOXES:
        r = 6
        parts.append(f'<g id="{bid}">')
        parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" ry="{r}" '
            f'fill="#FFFFFF" stroke="{INK}" stroke-width="2.2"/>'
        )
        parts.append(
            f'<path d="M {x + r} {y} H {x + w - r} Q {x + w} {y} {x + w} {y + r} '
            f'V {y + 44} H {x} V {y + r} Q {x} {y} {x + r} {y} Z" '
            f'fill="{HEADER_BG}" stroke="{INK}" stroke-width="2.0"/>'
        )
        parts.append(
            f'<text x="{x + 14}" y="{y + 29}" font-family="{FONT}" font-size="18.5" '
            f'font-weight="700" fill="{INK}">{html.escape(title)}</text>'
        )
        n = len(lines)
        step = 40 if n == 6 else 35
        start_y = y + 80 if n == 6 else y + 76
        for idx, segs in enumerate(lines):
            ly = start_y + idx * step
            tspans = "".join(_seg_tspan(t, s) for t, s in segs)
            parts.append(
                f'<text x="{x + 14}" y="{ly}" font-family="{FONT}" font-size="16.2" '
                f'xml:space="preserve">{tspans}</text>'
            )
        parts.append("</g>")

    # Row 1 horizontal arrows
    parts.append(f'<line x1="388" y1="168" x2="430" y2="168" stroke="{INK}" stroke-width="2.4" marker-end="url(#arr)"/>')
    parts.append(
        f'<text x="410" y="156" text-anchor="middle" font-family="{FONT}" font-size="12.5" '
        f'font-weight="700" fill="{INK}">分层</text>'
    )
    parts.append(f'<line x1="807" y1="168" x2="849" y2="168" stroke="{INK}" stroke-width="2.4" marker-end="url(#arr)"/>')
    parts.append(
        f'<text x="829" y="156" text-anchor="middle" font-family="{FONT}" font-size="12.5" '
        f'font-weight="700" fill="{INK}">配额</text>'
    )

    # Row 1 -> Row 2 clean elbow connector (③ bottom -> left -> ④ top)
    parts.append(
        f'<path d="M 1039 324 V 355 H 201 V 383" fill="none" stroke="{INK}" '
        f'stroke-width="2.4" marker-end="url(#arr)"/>'
    )
    parts.append(f'<rect x="526" y="341" width="188" height="28" rx="4" fill="#FFFFFF" stroke="{INK}" stroke-width="1.3"/>')
    parts.append(
        f'<text x="620" y="360" text-anchor="middle" font-family="{FONT}" font-size="14" '
        f'font-weight="700" fill="{INK}">考题清单与交互配置</text>'
    )

    # Row 2 horizontal arrows
    parts.append(f'<line x1="388" y1="544" x2="430" y2="544" stroke="{INK}" stroke-width="2.4" marker-end="url(#arr)"/>')
    parts.append(
        f'<text x="410" y="532" text-anchor="middle" font-family="{FONT}" font-size="12.5" '
        f'font-weight="700" fill="{INK}">真值</text>'
    )
    parts.append(f'<line x1="807" y1="544" x2="849" y2="544" stroke="{INK}" stroke-width="2.4" marker-end="url(#arr)"/>')
    parts.append(
        f'<text x="829" y="532" text-anchor="middle" font-family="{FONT}" font-size="12.5" '
        f'font-weight="700" fill="{INK}">载体</text>'
    )

    # Bottom dashed QC feedback loop (⑥ bottom -> ⑤ bottom)
    parts.append(
        f'<path d="M 1039 702 V 736 H 620 V 705" fill="none" stroke="{INK}" '
        f'stroke-width="2.2" stroke-dasharray="8 5" marker-end="url(#arr)"/>'
    )
    parts.append(f'<rect x="646" y="721" width="368" height="29" rx="4" fill="#FFFFFF" stroke="{INK}" stroke-width="1.2" stroke-dasharray="4 3"/>')
    parts.append(
        f'<text x="830" y="741" text-anchor="middle" font-family="{FONT}" font-size="13.8" font-weight="700">'
        f'<tspan fill="{RED}">不通过回环：</tspan><tspan fill="{INK}">错题单独重写 / 缺口维度定向补齐</tspan></text>'
    )

    parts.append("</svg>")
    return "\n".join(parts)


def export_png(svg_text: str, out_png: pathlib.Path) -> None:
    edge = pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    if not edge.exists():
        edge = pathlib.Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")
    with tempfile.TemporaryDirectory() as tmp:
        tdir = pathlib.Path(tmp)
        html_p = tdir / "diag.html"
        pdf_p = tdir / "diag.pdf"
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
        pix = doc[0].get_pixmap(dpi=200)
        pix.save(out_png)
        doc.close()
        logger.info("Rendered high-res PNG -> %s (%dx%d, %d bytes)", out_png.name, pix.width, pix.height, out_png.stat().st_size)


def main() -> None:
    svg_text = render_svg()
    SVG_OUT.write_text(svg_text, encoding="utf-8")
    logger.info("Wrote B&W+Red-accent drawio SVG -> %s (%d bytes)", SVG_OUT.name, SVG_OUT.stat().st_size)
    export_png(svg_text, PNG_OUT)


if __name__ == "__main__":
    main()
