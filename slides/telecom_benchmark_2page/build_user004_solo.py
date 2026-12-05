# -*- coding: utf-8 -*-
"""Build standalone 1-page detailed USER_004 end-to-end real pipeline walkthrough
(HTML + PDF + 100% native editable B&W PPTX with Huawei-red panel headers, zero tables, zero screenshots).
Does NOT touch any existing main deck or backup files the user is currently editing.
"""
from __future__ import annotations

import html
import logging
import pathlib
import re
import subprocess
import sys

import pymupdf as fitz

BASE = pathlib.Path(__file__).resolve().parent
REPO = BASE.parent.parent
OUT = BASE / "output"
LAVISH = REPO / ".lavish"
TEMPLATE_PPTX = LAVISH / "fused_profile_and_evaluation_huawei_ppt.pptx"
HW_LOGO = REPO / ".agents" / "skills" / "huawei-html-ppt" / "assets" / "huawei-logo.png"

sys.path.insert(0, str(BASE.parent / "benchmark_insights" / "scripts"))
from pptx_engine import DeckBuilder, SlideBuilder, emu  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

HW_RED = "C00000"
INK = "111111"
MUTED = "555555"
PANEL = "F4F5F7"

DATA = {
    "eyebrow": "Backup 2 · 真实流水线端到端实证 · batch_01_minimal_6u",
    "title": "附录二：单用户全链路真实构造样例（USER_004 · 高校研究生）",
    "labels": ["样本", "全链"],
    "summary": [
        "脱敏样本 [[USER_004]]（Eval 分区 · 中活跃 30 天 · [[高校研究生]] · 标准档 MOS≥2.5），5G 占比 [[92.9%]] / 工作日 100% / 8 基站，主性格为[[爱吐槽跑题型]]，含 3 处基站-场所关联与 4 个简称。",
        "产出 [[26 条历史载体]]（网元单据 20 + 对话 4 + 半结构化 2）与 [[8 道考题]]（自然语言 6 + 半结构化 2），完整串通“底库建档 → 四阶段记忆演进 → 5 种双源配合 → 动态多轮考题闭环”。"
    ],
    "zone1": {
        "title": "① 底库画像、隔离映射与 5 种双源配合",
        "rows": [
            ("底库与标签", "seed_8618236172162 · 30 天忙闲交替(主线+1支线) · 活跃 12–14 点；高频通勤切站 / 低时延强敏感 / 套餐边界谨慎 / 多任务并行"),
            ("基站↔场所", "[[4600040380A↔实验室工位]] · [[4600040386A↔宿舍书桌]] · 4600040493D↔通勤地铁/公交"),
            ("个性化简称", "[[视频例会]](腾讯会议) · B站 · 农药 · 素材盘"),
            ("26 条配合", "纯静默单据 ×13 · 短时/并行噪音 ×4 · 纯对话 ×4 · [[先对话后单据 ×3]] · [[异常单触发对话 ×2]]"),
        ],
    },
    "zone2": {
        "title": "② 四阶段时间锚点与节点级记忆演进（n01 → n26 精确溯源）",
        "stages": [
            ("01-19 阶段一 (n07)", "n01–n03/n05/n06 绑定实验室与“视频例会”，提炼腾讯会议 [[720P/80ms]](5次, MOS 4.546)；过滤 n04 3m 短时单与 n07 优酷纯咨询；[[挂考题 A 测 80ms]]"),
            ("01-23 阶段二 (n13)", "n08(01-20 14:20)对话将实验室时延 [[80ms→50ms]](MOS 4.657)；n09 4G 卡顿(202.5ms/840s)触发 n10 宿舍[[7 天改钉钉]]+沉淀降档边界与切 4G 试行"),
            ("01-29 阶段三 (n15)", "过滤 n14 2m 并行噪音单；宿舍 7 天钉钉于 01-28 16:52 [[到期自动回退]]归档严禁误召；实验室腾讯会议按 50ms 继续累计"),
            ("02-11 最终态 (n26)", "n16 沉淀抖音开/看播二选一经验；n17 实测更卡[[推翻作废切 4G]]；终态 1 活跃偏好(14次)+1 过期+2 有效经验+1 作废；[[挂其余 7 题]]"),
        ],
    },
    "zone3": {
        "title": "③ 真实底层载体载荷样例（单据仅基站 · 对话仅地名 · 区分运行与上报）",
        "cards": [
            (
                "网元单据（20 条 · 仅基站号 · 实测参数与 MOS 核算）",
                "• [[顺畅 n01]]：运行 01-11 14:03–15:03(60m) → [[15:10 上报]]｜5G·4600040380A｜80ms / 2Mbps / 卡顿 0.6s / MOS 4.546\n"
                "• [[卡顿 n09]]：运行 01-21 16:05–16:45(40m) → 16:53 上报｜4G·4600040386A｜202.5ms / 丢包 2% / 卡顿 840s / MOS 2.869；[[噪音 n04]]：微信语音 3m 不入偏好"
            ),
            (
                "半结构化对话（n05 / n08 · 3GPP 8 字段 JSON）",
                "• n05：Object=视频例会·视频会议｜Constraint=实验室工位 14:00-15:00｜target=[[720P ≤80ms]]\n"
                "• n08：Object=腾讯会议·视频会议｜Constraint=长期生效覆盖旧参数｜target=[[720P ≤50ms]]（双源冲突裁决）"
            ),
            (
                "自然语言对话（4 段 · 仅地名无基站）",
                "• n07 优酷“先问问暂不开” · n10 宿舍 7 天改钉钉并声明“5G 满格室内绝不降画质” · n16 抖音开/看播二选一 · n17 推翻切 4G 建议作废"
            ),
        ],
    },
    "zone4": {
        "title": "④ 一正一反真实考题全链路走查（输入 → 动态多轮参考问答 → 判分要点）",
        "probes": [
            (
                "考题 A · 正例（自然语言 · 01-20 11:46 · 阶段一冻结切点 · 单轮记忆快路径）",
                "• 提问：“哎，今天下午 1 点到 2 点实验室工位有个视频例会，[[老样子就行]]，能帮我保一下吗？”\n"
                "• 闭环：溯源 n01–n03/n05/n06，[[精确命中 n08 改 50ms 之前的 720P / ≤80ms]]（MOS 4.546）；1 轮直出方案待确认、零冗余追问，并校验 46000/80毫秒/MOS 等 18 个禁用词零泄露"
            ),
            (
                "考题 B · 反例（3GPP 8 字段半结构化 · 02-15 14:22 · 期末切点 · 防纯咨询误写）",
                "• 提问：Object=优酷·视频点播｜Constraint=15:15-16:15 实验室工位｜[[target=未填写（待确认）]]\n"
                "• 闭环：n07 纯咨询未写入记忆，[[严禁盲猜]] → T1 追问画质/时延 → [[挤牙膏型模拟器]] T2 补 720P/≤80ms → Agent 出方案（MOS 4.353）→ T3 确认开启"
            ),
        ],
        "extra_note": "其余 6 题覆盖补充：同用户另配 6 题，覆盖抖音二选一程序经验、B 站冷启防盲猜、跨时段双意图、否定保护（开钉钉不动腾讯会议）、跑题吐槽拉回与套餐超限协商。"
    },
}


def parse_runs(text: str, pt: float, base_bold: bool = False, base_color: str = INK) -> list[tuple[str, float, bool, str]]:
    out: list[tuple[str, float, bool, str]] = []
    for part in re.split(r"(\[\[.*?\]\])", text):
        if not part:
            continue
        if part.startswith("[[") and part.endswith("]]"):
            out.append((part[2:-2], pt, True, HW_RED))
        else:
            out.append((part, pt, base_bold, base_color))
    return out or [(text, pt, base_bold, base_color)]


def hl_html(text: str) -> str:
    esc = html.escape(text).replace("\n", "<br/>")
    return re.sub(r"\[\[(.*?)\]\]", r'<span class="hl">\1</span>', esc)


def _add_arrow_pptx(sb: SlideBuilder, x1: float, y1: float, x2: float, y2: float) -> None:
    sid = sb._alloc_id()
    ox, oy = min(x1, x2), min(y1, y2)
    cx, cy = abs(x2 - x1), abs(y2 - y1)
    attrs = ""
    if x2 < x1:
        attrs += ' flipH="1"'
    if y2 < y1:
        attrs += ' flipV="1"'
    sb.shapes.append(
        f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{sid}" name="Arrow {sid}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
        f'<p:spPr><a:xfrm{attrs}><a:off x="{emu(ox)}" y="{emu(oy)}"/><a:ext cx="{emu(cx)}" cy="{emu(cy)}"/></a:xfrm>'
        f'<a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
        f'<a:ln w="19050"><a:solidFill><a:srgbClr val="{INK}"/></a:solidFill>'
        f'<a:tailEnd type="triangle" w="med" len="med"/></a:ln></p:spPr></p:cxnSp>'
    )


def render_pptx(sb: SlideBuilder) -> None:
    d = DATA
    sb.add_textbox(7.2, 0.08, 5.71, 0.24, [
        {"runs": [(d["eyebrow"], 8.5, False, MUTED)], "align": "r", "spc_aft": 0.0}
    ], pad=(0.02, 0.0, 0.02, 0.0))
    sb.add_textbox(0.42, 0.24, 12.49, 0.44, [
        {"runs": [(d["title"], 18.6, True, HW_RED)], "spc_aft": 0.0}
    ], anchor="ctr", pad=(0.02, 0.0, 0.02, 0.0))
    sb.add_rect(0.42, 0.72, 12.49, 0.025, fill=HW_RED)

    pair_w = (12.49 - 0.18) / 2.0
    for i in range(2):
        px = 0.42 + i * (pair_w + 0.18)
        sb.add_rect(px, 0.85, pair_w, 0.78, fill=PANEL)
        sb.add_rect(px, 0.85, 0.40, 0.78, fill=HW_RED)
        sb.add_textbox(px, 0.85, 0.40, 0.78, [
            {"runs": [("\n".join(list(d["labels"][i])), 11.8, True, "FFFFFF")], "align": "ctr", "spc_aft": 0.0, "line_spc": 105000}
        ], anchor="ctr", pad=(0.02, 0.02, 0.02, 0.02))
        sb.add_textbox(px + 0.46, 0.87, pair_w - 0.52, 0.74, [
            {"runs": parse_runs(d["summary"][i], 9.8, False, INK), "spc_aft": 0.0, "line_spc": 114000}
        ], anchor="ctr", pad=(0.04, 0.02, 0.04, 0.02))

    # Row 1: Zone 1 (left) -> arrow -> Zone 2 (right 4-stage timeline)
    ty, th = 1.84, 2.04
    z1_x, z1_w = 0.42, 4.30
    sb.add_rect(z1_x, ty, z1_w, th, fill="FFFFFF", line_color=INK, line_pt=1.0)
    sb.add_textbox(z1_x + 0.12, ty - 0.13, 3.10, 0.25, [
        {"runs": [(d["zone1"]["title"], 10.6, True, HW_RED)], "spc_aft": 0.0}
    ], fill="FFFFFF", anchor="ctr", pad=(0.04, 0.0, 0.04, 0.0))

    z1_rows = d["zone1"]["rows"]
    z1_weights = [1.35, 1.0, 0.78, 1.15]
    rgap = 0.055
    usable = th - 0.26 - rgap * (len(z1_rows) - 1)
    ry = ty + 0.17
    for (rk, rv), wt in zip(z1_rows, z1_weights):
        rh = usable * (wt / sum(z1_weights))
        sb.add_rect(z1_x + 0.09, ry, z1_w - 0.18, rh, fill="F8F9FA", line_color=INK, line_pt=0.65, rounded=True)
        sb.add_textbox(z1_x + 0.14, ry, 0.84, rh, [
            {"runs": [(rk, 7.8, True, INK)], "spc_aft": 0.0}
        ], anchor="ctr", pad=(0.01, 0.0, 0.01, 0.0))
        sb.add_textbox(z1_x + 0.98, ry, z1_w - 1.10, rh, [
            {"runs": parse_runs(rv, 7.4, False, INK), "spc_aft": 0.0, "line_spc": 109000}
        ], anchor="ctr", pad=(0.02, 0.0, 0.02, 0.0))
        ry += rh + rgap

    _add_arrow_pptx(sb, z1_x + z1_w + 0.03, ty + th / 2, 4.98, ty + th / 2)

    z2_x, z2_w = 5.01, 7.90
    sb.add_rect(z2_x, ty, z2_w, th, fill="FFFFFF", line_color=INK, line_pt=1.0)
    sb.add_textbox(z2_x + 0.12, ty - 0.13, 4.30, 0.25, [
        {"runs": [(d["zone2"]["title"], 10.6, True, HW_RED)], "spc_aft": 0.0}
    ], fill="FFFFFF", anchor="ctr", pad=(0.04, 0.0, 0.04, 0.0))

    stages = d["zone2"]["stages"]
    sgap = 0.15
    sw = (z2_w - 0.24 - sgap * 3) / 4.0
    sy, sh = ty + 0.20, th - 0.28
    for idx, (shdr, sbody) in enumerate(stages):
        sx = z2_x + 0.12 + idx * (sw + sgap)
        sb.add_rect(sx, sy, sw, sh, fill="FFFFFF", line_color=INK, line_pt=0.85, rounded=True)
        sb.add_rect(sx, sy, sw, 0.27, fill="F2F2F2", line_color=INK, line_pt=0.85)
        sb.add_textbox(sx, sy, sw, 0.27, [
            {"runs": [(shdr, 8.2, True, HW_RED if idx in (0, 1, 3) else INK)], "align": "ctr", "spc_aft": 0.0}
        ], anchor="ctr", pad=(0.01, 0.0, 0.01, 0.0))
        sb.add_textbox(sx + 0.04, sy + 0.30, sw - 0.08, sh - 0.33, [
            {"runs": parse_runs(sbody, 7.3, False, INK), "spc_aft": 0.0, "line_spc": 112000}
        ], anchor="t", pad=(0.02, 0.01, 0.02, 0.01))
        if idx < 3:
            _add_arrow_pptx(sb, sx + sw + 0.02, sy + sh / 2, sx + sw + sgap - 0.02, sy + sh / 2)

    # Row 2: Zone 3 (left carriers) & Zone 4 (right 2 deep probes + 6-probe summary)
    by, bh = 4.06, 2.88
    bgap = 0.18
    z3_w = 5.76
    z4_w = 12.49 - z3_w - bgap
    z3_x = 0.42
    z4_x = z3_x + z3_w + bgap

    sb.add_rect(z3_x, by, z3_w, bh, fill="FFFFFF", line_color=INK, line_pt=1.0)
    sb.add_textbox(z3_x + 0.12, by - 0.13, 4.95, 0.25, [
        {"runs": [(d["zone3"]["title"], 10.6, True, HW_RED)], "spc_aft": 0.0}
    ], fill="FFFFFF", anchor="ctr", pad=(0.04, 0.0, 0.04, 0.0))

    z3_cards = d["zone3"]["cards"]
    z3_w_wts = [1.45, 1.05, 0.85]
    cgap = 0.07
    c_usable = bh - 0.28 - cgap * 2
    cy = by + 0.18
    for (ctitle, cbody), wt in zip(z3_cards, z3_w_wts):
        ch = c_usable * (wt / sum(z3_w_wts))
        sb.add_rect(z3_x + 0.09, cy, z3_w - 0.18, ch, fill="F8F9FA", line_color=INK, line_pt=0.75, rounded=True)
        sb.add_rect(z3_x + 0.09, cy, 0.05, ch, fill=INK)
        paras = [{"runs": [(ctitle, 8.0, True, INK)], "spc_aft": 1.2, "line_spc": 106000}]
        for ln in cbody.split("\n"):
            paras.append({"runs": parse_runs(ln, 7.4, False, INK), "spc_aft": 1.0, "line_spc": 110000})
        sb.add_textbox(z3_x + 0.18, cy + 0.03, z3_w - 0.29, ch - 0.05, paras, anchor="ctr", pad=(0.02, 0.01, 0.02, 0.01))
        cy += ch + cgap

    sb.add_rect(z4_x, by, z4_w, bh, fill="FFFFFF", line_color=INK, line_pt=1.0)
    sb.add_textbox(z4_x + 0.12, by - 0.13, 5.20, 0.25, [
        {"runs": [(d["zone4"]["title"], 10.6, True, HW_RED)], "spc_aft": 0.0}
    ], fill="FFFFFF", anchor="ctr", pad=(0.04, 0.0, 0.04, 0.0))

    p_h = 1.04
    py = by + 0.18
    for ptitle, pbody in d["zone4"]["probes"]:
        sb.add_rect(z4_x + 0.09, py, z4_w - 0.18, p_h, fill="FFFFFF", line_color=INK, line_pt=0.8, rounded=True)
        sb.add_rect(z4_x + 0.09, py, 0.05, p_h, fill=HW_RED)
        paras = [{"runs": [(ptitle, 8.1, True, HW_RED)], "spc_aft": 1.4, "line_spc": 106000}]
        for ln in pbody.split("\n"):
            paras.append({"runs": parse_runs(ln, 7.6, False, INK), "spc_aft": 1.2, "line_spc": 111000})
        sb.add_textbox(z4_x + 0.18, py + 0.03, z4_w - 0.29, p_h - 0.06, paras, anchor="ctr", pad=(0.02, 0.01, 0.02, 0.01))
        py += p_h + 0.08

    # Bottom summary bar for remaining 6 probes
    nh = by + bh - py - 0.08
    sb.add_rect(z4_x + 0.09, py, 0.05, nh, fill=INK)
    sb.add_textbox(z4_x + 0.18, py, z4_w - 0.27, nh, [
        {"runs": parse_runs(d["zone4"]["extra_note"], 7.7, False, INK), "spc_aft": 0.0, "line_spc": 112000}
    ], anchor="ctr", pad=(0.02, 0.01, 0.02, 0.01))

    sb.add_textbox(0.42, 7.06, 5.0, 0.28, [
        {"runs": [("Backup 02    Huawei Confidential", 8.5, False, MUTED)], "spc_aft": 0.0}
    ], anchor="ctr", pad=(0.0, 0.0, 0.0, 0.0))
    if HW_LOGO.exists():
        sb.add_image(11.75, 7.02, 1.16, 0.32, HW_LOGO)


def render_html_and_pdf() -> tuple[pathlib.Path, pathlib.Path]:
    d = DATA
    logo_uri = HW_LOGO.as_uri() if HW_LOGO.exists() else ""
    z1_wts = [1.35, 1.0, 0.78, 1.15]
    z1_rows = "".join(
        f'<div class="kv-row" style="flex:{wt}"><span class="kv-k">{html.escape(k)}</span><span class="kv-v">{hl_html(v)}</span></div>'
        for (k, v), wt in zip(d["zone1"]["rows"], z1_wts)
    )
    stages = []
    for idx, (sh, sb_txt) in enumerate(d["zone2"]["stages"]):
        cls = "st-hdr red" if idx in (0, 1, 3) else "st-hdr"
        stages.append(f'<div class="stage-box"><div class="{cls}">{html.escape(sh)}</div><p>{hl_html(sb_txt)}</p></div>')
        if idx < 3:
            stages.append('<div class="stage-arr">→</div>')

    z3_wts = [1.45, 1.05, 0.85]
    z3_cards = "".join(
        f'<div class="mini-card gray" style="flex:{wt}"><div class="mc-tag">{html.escape(t)}</div><div class="mc-desc">{hl_html(b)}</div></div>'
        for (t, b), wt in zip(d["zone3"]["cards"], z3_wts)
    )
    z4_probes = "".join(
        f'<div class="mini-card red-left"><div class="mc-tag red">{html.escape(t)}</div><div class="mc-desc">{hl_html(b)}</div></div>'
        for t, b in d["zone4"]["probes"]
    )

    html_text = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"/>
<title>{html.escape(d['title'])}</title>
<style>
@page {{ size: 1280px 720px; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; background: #fff; font-family: "Microsoft YaHei", "PingFang SC", sans-serif; color: #111; }}
.slide {{ position: relative; width: 1280px; height: 720px; padding: 24px 36px 40px; background: #fff; overflow: hidden; }}
.eyebrow {{ position: absolute; top: 8px; right: 36px; font-size: 11.5px; color: #666; }}
h1 {{ margin: 4px 0 0; font-size: 23.2px; line-height: 1.25; color: #C00000; font-weight: 700; }}
.head-rule {{ height: 2.5px; background: #C00000; margin-top: 8px; }}
.summary {{ display: flex; gap: 16px; margin-top: 10px; }}
.pair {{ flex: 1; display: flex; background: #F4F5F7; min-height: 66px; align-items: stretch; }}
.pair strong {{ width: 38px; background: #C00000; color: #fff; font-size: 15px; display: flex; align-items: center; justify-content: center; writing-mode: vertical-rl; letter-spacing: 3px; flex-shrink: 0; }}
.pair p {{ margin: 6px 10px; font-size: 12.8px; line-height: 1.38; color: #111; }}
.frame {{ position: relative; border: 1.2px solid #111; padding: 14px 9px 7px; display: flex; flex-direction: column; justify-content: space-between; background: #fff; }}
.frame h2 {{ position: absolute; top: -13px; left: 10px; margin: 0; padding: 0 6px; background: #fff; font-size: 14px; line-height: 24px; color: #C00000; font-weight: 700; }}
.hl {{ color: #C00000; font-weight: 700; }}
.footer {{ position: absolute; left: 36px; right: 36px; bottom: 10px; display: flex; justify-content: space-between; align-items: center; font-size: 11.5px; color: #666; }}
.footer img {{ height: 24px; }}
.r1 {{ display: flex; align-items: center; gap: 6px; margin-top: 16px; height: 202px; }}
.z1 {{ flex: 0 0 416px; height: 100%; }}
.z2 {{ flex: 1; height: 100%; }}
.big-arr {{ font-size: 20px; font-weight: 700; color: #111; flex-shrink: 0; }}
.kv-stack {{ display: flex; flex-direction: column; gap: 4.5px; flex: 1; padding-top: 2px; }}
.kv-row {{ display: flex; align-items: center; gap: 6px; border: 0.9px solid #111; border-radius: 4px; background: #F8F9FA; padding: 3px 7px; }}
.kv-k {{ font-size: 11.2px; font-weight: 700; color: #111; width: 68px; flex-shrink: 0; }}
.kv-v {{ font-size: 10.8px; line-height: 1.3; color: #222; word-break: normal; overflow-wrap: anywhere; }}
.stages-row {{ display: flex; align-items: stretch; gap: 5px; flex: 1; padding-top: 3px; }}
.stage-box {{ flex: 1; border: 1.1px solid #111; border-radius: 5px; display: flex; flex-direction: column; overflow: hidden; background: #fff; }}
.st-hdr {{ background: #F2F2F2; border-bottom: 1px solid #111; padding: 4px 3px; text-align: center; font-size: 11.6px; font-weight: 700; color: #111; }}
.st-hdr.red {{ color: #C00000; }}
.stage-box p {{ margin: 5px 6px; font-size: 10.9px; line-height: 1.36; color: #111; word-break: normal; overflow-wrap: anywhere; }}
.stage-arr {{ display: flex; align-items: center; font-size: 14px; font-weight: 700; color: #111; flex-shrink: 0; }}
.r2 {{ display: flex; gap: 15px; margin-top: 16px; height: 288px; }}
.z3 {{ flex: 0 0 558px; height: 100%; }}
.z4 {{ flex: 1; height: 100%; }}
.mini-stack {{ display: flex; flex-direction: column; gap: 6px; flex: 1; padding-top: 2px; }}
.mini-card {{ flex: 1; border: 1px solid #111; border-left: 4px solid #111; border-radius: 4px; padding: 5px 8px; display: flex; flex-direction: column; justify-content: center; background: #fff; }}
.mini-card.gray {{ background: #F8F9FA; }}
.mini-card.red-left {{ border-left-color: #C00000; }}
.mc-tag {{ font-size: 11.5px; font-weight: 700; color: #111; margin-bottom: 2px; }}
.mc-tag.red {{ color: #C00000; }}
.mc-desc {{ font-size: 10.9px; line-height: 1.34; color: #222; word-break: normal; overflow-wrap: anywhere; }}
.extra-bar {{ border-left: 4px solid #111; padding: 3px 0 3px 8px; font-size: 11.1px; line-height: 1.34; color: #222; margin-top: 6px; }}
</style></head><body>
<div class="slide">
  <div class="eyebrow">{html.escape(d['eyebrow'])}</div>
  <h1>{html.escape(d['title'])}</h1>
  <div class="head-rule"></div>
  <div class="summary">
    <div class="pair"><strong>{html.escape(d['labels'][0])}</strong><p>{hl_html(d['summary'][0])}</p></div>
    <div class="pair"><strong>{html.escape(d['labels'][1])}</strong><p>{hl_html(d['summary'][1])}</p></div>
  </div>
  <div class="r1">
    <section class="frame z1"><h2>{html.escape(d['zone1']['title'])}</h2><div class="kv-stack">{z1_rows}</div></section>
    <div class="big-arr">→</div>
    <section class="frame z2"><h2>{html.escape(d['zone2']['title'])}</h2><div class="stages-row">{''.join(stages)}</div></section>
  </div>
  <div class="r2">
    <section class="frame z3"><h2>{html.escape(d['zone3']['title'])}</h2><div class="mini-stack">{z3_cards}</div></section>
    <section class="frame z4"><h2>{html.escape(d['zone4']['title'])}</h2><div class="mini-stack">{z4_probes}</div><div class="extra-bar">{hl_html(d['zone4']['extra_note'])}</div></section>
  </div>
  <div class="footer"><span>Backup 02 &nbsp;&nbsp;&nbsp; Huawei Confidential</span>{f'<img src="{logo_uri}" alt="Huawei"/>' if logo_uri else ''}</div>
</div></body></html>"""

    html_p = OUT / "附录二_USER004全链路真实构造样例_单页.html"
    pdf_p = OUT / "附录二_USER004全链路真实构造样例_单页.pdf"
    html_p.write_text(html_text, encoding="utf-8")

    edge = pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    if not edge.exists():
        edge = pathlib.Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")
    subprocess.run(
        [str(edge), "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf_p}", html_p.as_uri()],
        check=True,
    )
    logger.info("Rendered standalone USER_004 HTML & PDF -> %s (%d bytes)", pdf_p.name, pdf_p.stat().st_size)
    return html_p, pdf_p


def main() -> None:
    _, pdf_p = render_html_and_pdf()

    deck = DeckBuilder(TEMPLATE_PPTX)
    render_pptx(deck.new_slide(bg_color="FFFFFF"))
    deck.finalize_footers = lambda: None  # type: ignore[method-assign]
    out_pptx = OUT / "附录二_USER004全链路真实构造样例_单页.pptx"
    deck.save(out_pptx)
    logger.info("Saved standalone editable USER_004 PPTX -> %s (%d bytes)", out_pptx.name, out_pptx.stat().st_size)

    doc = fitz.open(pdf_p)
    blocks = [b for b in doc[0].get_text("blocks") if b[1] < 512]
    max_y = max((b[3] for b in blocks), default=0)
    logger.info("USER_004 PDF bounds: rect=%s, max_content_y=%.1f (limit ~506)", doc[0].rect, max_y)
    doc[0].get_pixmap(dpi=180).save(OUT / "preview_user004_solo.png")
    doc.close()


if __name__ == "__main__":
    main()
