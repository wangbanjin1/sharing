# -*- coding: utf-8 -*-
"""融合公开对话 Benchmark 全表、代表记忆论文矩阵与 15 份 Excalidraw 笔记（含 37 张原论文高清图），
采用两遍排版生成带精确页码点线目录、页码页脚与原生 PDF 侧边栏书签的 A4 横向 PDF。
"""
from __future__ import annotations

import html
import logging
import pathlib
import re
import shutil
import subprocess
import tempfile
import fitz  # pymupdf

from source_parser import (
    CANDIDATE_MD,
    EXCALIDRAW_ROOT,
    INTENT_MD,
    MEMORY_MATRIX_MD,
    ExcalidrawNote,
    load_all_excalidraw_notes,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

ROOT = pathlib.Path(__file__).resolve().parent.parent
ORIG_IMG_DIR = ROOT / "assets" / "orig"
LAVISH_DIR = ROOT.parent.parent / ".lavish"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def esc(s: str) -> str:
    return html.escape(s, quote=False)


def copy_orig_img(src: pathlib.Path) -> str:
    ORIG_IMG_DIR.mkdir(parents=True, exist_ok=True)
    dst = ORIG_IMG_DIR / src.name
    if not dst.exists() or dst.stat().st_size != src.stat().st_size:
        shutil.copy2(src, dst)
    return f"assets/orig/{src.name}"


def md_inline(text: str) -> str:
    s = re.sub(r"\bvs\.\s*", "对比 ", text, flags=re.I)
    s = re.sub(r"\s+vs\s+", " 对比 ", s, flags=re.I)
    s = s.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2" target="_blank">\1</a>', s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    s = s.replace("\n", "<br/>")
    return s


def render_markdown_to_html(
    md_path: pathlib.Path,
    skip_h1: bool = True,
    demote_by: int = 1,
    skip_h2_keywords: tuple[str, ...] = (),
    id_prefix: str = "",
    toc_collector: list[tuple[int, str, str]] | None = None,
    toc_h_levels: tuple[int, ...] = (),
) -> str:
    """高保真渲染 Markdown，支持按标题过滤内部章节并自动注册目录锚点。"""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)
    skipping_h2 = False
    sec_counter = 0

    while i < n:
        ln = lines[i].rstrip()
        stripped = ln.strip()
        if not stripped or stripped == "---":
            i += 1
            continue

        m_h = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_h:
            lvl = len(m_h.group(1))
            title = m_h.group(2).strip()
            if lvl == 2:
                skipping_h2 = any(k in title for k in skip_h2_keywords)
            if skipping_h2:
                i += 1
                continue
            if lvl == 1 and skip_h1:
                i += 1
                continue
            hlvl = min(5, lvl + demote_by)
            clean_title = re.sub(r"`([^`]+)`", r"\1", title).strip("：: ")
            anchor_attr = ""
            if toc_collector is not None and lvl in toc_h_levels:
                sec_counter += 1
                aid = f"{id_prefix}-{sec_counter}"
                anchor_attr = f' id="{aid}"'
                toc_collector.append((2, aid, clean_title))
            out.append(f"<h{hlvl}{anchor_attr}>{md_inline(title)}</h{hlvl}>")
            i += 1
            continue

        if skipping_h2:
            i += 1
            continue

        # Obsidian image ![[file.png]]
        m_img = re.match(r"^!\[\[([^\]]+\.png)\]\]$", stripped)
        if m_img:
            img_name = m_img.group(1)
            cand = EXCALIDRAW_ROOT / img_name
            if cand.exists():
                rel = copy_orig_img(cand)
                out.append(
                    f'<div class="figure-wrap"><img src="{rel}" alt="{esc(img_name)}" '
                    f'style="max-height:112mm;width:auto;max-width:100%;margin:0 auto;display:block;"/>'
                    f'<p class="figure-caption"><strong>原图：{esc(img_name)}</strong><br/>&emsp;&emsp;本地对话 Benchmark 语料与源码实测概览。</p></div>'
                )
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|[\s:\-|]+\|?$", lines[i + 1].strip()):
            tbl_lines = [stripped]
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i].strip())
                i += 1

            def split_row(r: str) -> list[str]:
                return [c.strip() for c in r.strip().strip("|").split("|")]

            hdrs = split_row(tbl_lines[0])
            rows = [split_row(r) for r in tbl_lines[1:]]
            cls = "compact-table" if len(hdrs) >= 6 else "data-table"
            th_html = "".join(f"<th>{md_inline(h)}</th>" for h in hdrs)
            tb_html = []
            for r in rows:
                padded = r + [""] * max(0, len(hdrs) - len(r))
                tds = "".join(f"<td>{md_inline(c)}</td>" for c in padded[: len(hdrs)])
                tb_html.append(f"<tr>{tds}</tr>")
            out.append(f'<table class="{cls}"><thead><tr>{th_html}</tr></thead><tbody>{"".join(tb_html)}</tbody></table>')
            continue

        # Blockquote
        if stripped.startswith(">"):
            q_lines = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(f'<div class="tcolorbox box-note"><p>{md_inline("<br/>".join(q_lines))}</p></div>')
            continue

        # List
        if re.match(r"^([-*]|\d+\.)\s+", stripped):
            is_ol = bool(re.match(r"^\d+\.\s+", stripped))
            tag = "ol" if is_ol else "ul"
            items = []
            while i < n and re.match(r"^(\s*[-*]|\s*\d+\.)\s+", lines[i]):
                item_txt = re.sub(r"^(\s*[-*]|\s*\d+\.)\s+", "", lines[i]).strip()
                item_txt = re.sub(r"^\[[ xX]\]\s*", "", item_txt)
                items.append(f"<li>{md_inline(item_txt)}</li>")
                i += 1
            out.append(f"<{tag}>{''.join(items)}</{tag}>")
            continue

        # Paragraph
        p_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if not nxt or nxt == "---" or nxt.startswith(("#", "|", ">", "![[")) or re.match(r"^([-*]|\d+\.)\s+", nxt):
                break
            p_lines.append(nxt)
            i += 1
        out.append(f'<p class="prose">{md_inline(" ".join(p_lines))}</p>')

    return "\n".join(out)


def render_excalidraw_note_html(note: ExcalidrawNote, idx_label: str) -> str:
    parts = [
        f'<article class="note-card" id="note-{esc(note.slug)}">',
        f'  <div class="note-header">',
        f'    <div class="note-kicker">{esc(idx_label)} · {esc(note.file_path.name)}</div>',
        f'    <h3>{esc(note.title)}</h3>',
        f'    <p class="note-sub">{md_inline(note.subtitle)}</p>',
        f'  </div>',
    ]
    if note.badges:
        b_html = "".join(
            f'<div class="badge-chip"><div class="badge-t">{esc(bt)}</div><div class="badge-d">{esc(bd)}</div></div>'
            for bt, bd in note.badges
        )
        parts.append(f'  <div class="badge-row">{b_html}</div>')

    for fpath, cap_t, cap_d in note.figures:
        rel = copy_orig_img(fpath)
        desc = cap_d if cap_d else "摘自原论文核心架构与实证图表。"
        parts.append(
            f'  <div class="figure-wrap">'
            f'<img src="{rel}" alt="{esc(fpath.name)}" class="orig-fig"/>'
            f'<p class="figure-caption"><strong>{esc(cap_t)}</strong><br/>&emsp;&emsp;{md_inline(desc)}</p>'
            f'</div>'
        )
    for epath in note.eq_images:
        rel = copy_orig_img(epath)
        parts.append(f'  <div class="eq-wrap"><img src="{rel}" alt="{esc(epath.name)}" class="eq-img"/></div>')

    if note.core_sections:
        parts.append(f'  <h4>{esc(note.core_heading or "核心定位与机制拆解")}</h4>')
        rows = "".join(
            f"<tr><td style='width:24%;font-weight:700;color:#1B365D;'>{md_inline(t)}</td><td>{md_inline(b)}</td></tr>"
            for t, b in note.core_sections
        )
        parts.append(f'  <table class="data-table"><tbody>{rows}</tbody></table>')

    for pg in note.pipelines:
        parts.append(f'  <h4>{esc(pg.title)}</h4>')
        if pg.subtitle:
            parts.append(f'  <p class="pipe-sub">{md_inline(pg.subtitle)}</p>')
        if pg.steps:
            rows = []
            for st, ss, sb in pg.steps:
                stage_cell = f"<strong>{esc(st)}</strong>" + (f"<br/><span class='muted-sm'>{esc(ss)}</span>" if ss else "")
                rows.append(f"<tr><td style='width:22%;'>{stage_cell}</td><td>{md_inline(sb)}</td></tr>")
            parts.append(
                f'  <table class="compact-table"><thead><tr><th>阶段环节</th><th>具体机制、阈值与触发时机</th></tr></thead>'
                f'<tbody>{"".join(rows)}</tbody></table>'
            )

    if note.empirical_body:
        parts.append(
            f'  <div class="tcolorbox box-summary">'
            f'<div class="box-title">{esc(note.empirical_title or "核心实证结论")}</div>'
            f'<p>{md_inline(note.empirical_body)}</p></div>'
        )
    if note.insight_body:
        parts.append(
            f'  <div class="tcolorbox box-note">'
            f'<div class="box-title">{esc(note.insight_title or "核心启发与边界")}</div>'
            f'<p>{md_inline(note.insight_body)}</p></div>'
        )
    for et, eb in note.extra_sections:
        parts.append(
            f'  <div class="tcolorbox box-warn">'
            f'<div class="box-title">{esc(et)}</div>'
            f'<p>{md_inline(eb)}</p></div>'
        )
    parts.append("</article>")
    return "\n".join(parts)


def build_toc_html(
    toc_entries: list[tuple[int, str, str]],
    page_map: dict[str, int],
) -> str:
    """生成带点线引导与精确页码的多级目录 HTML。"""
    items_html: list[str] = []
    for lvl, aid, title in toc_entries:
        pg = page_map.get(aid, 0)
        pg_txt = f"{pg}" if pg > 0 else "—"
        cls = "toc-l1" if lvl == 1 else "toc-l2"
        items_html.append(
            f'<li class="{cls}">'
            f'<a href="#{esc(aid)}">'
            f'<span class="toc-label">{esc(title)}</span>'
            f'<span class="toc-dots"></span>'
            f'<span class="toc-pg">{pg_txt}</span>'
            f'</a></li>'
        )
    return (
        '<section class="toc-page" id="toc-top">\n'
        '  <div class="toc-header">\n'
        '    <span class="toc-kicker">TABLE OF CONTENTS</span>\n'
        '    <h2>目 录</h2>\n'
        '  </div>\n'
        f'  <ul class="toc-tree">{"".join(items_html)}</ul>\n'
        '</section>\n'
    )


def build_body_and_toc() -> tuple[str, list[tuple[int, str, str]]]:
    mem_notes, rsi_notes = load_all_excalidraw_notes()
    toc_entries: list[tuple[int, str, str]] = []

    # 第一篇：11 个公开对话 Benchmark 实测全集
    toc_entries.append((1, "part1", "第一篇 · 对话意图表达变体、域外划分与 11 个对话 Benchmark 实测全集"))
    toc_entries.append((2, "p1-candidates", "1.0 分方向候选 Benchmark 清单总表"))
    p1_cand_html = render_markdown_to_html(CANDIDATE_MD, skip_h1=True, demote_by=1)
    p1_detail_html = render_markdown_to_html(
        INTENT_MD, skip_h1=True, demote_by=1,
        id_prefix="p1-b", toc_collector=toc_entries, toc_h_levels=(3,),
    )
    part1_html = (
        '<section id="part1" class="part-section">'
        '<h2>第一篇：对话意图表达变体、域外划分与 11 个对话 Benchmark 实测全集</h2>'
        '<div class="tcolorbox box-note"><div class="box-title">原始素材来源</div>'
        '<p>完整整合 <code>对话系统表达与域外闲聊Benchmark候选清单.md</code> 与 <code>意图表达变体与域外划分补充方案.md</code> 中全部 11 个公开对话 Benchmark 的实测数据、源码规则与正反原例。</p></div>'
        '<h3 id="p1-candidates">一、分方向候选 Benchmark 清单总表</h3>'
        + p1_cand_html
        + '<h3>二、11 个对话 Benchmark 语料与源码全量细项拆解</h3>'
        + p1_detail_html
        + "</section>"
    )

    # 第二篇：长期记忆代表论文 11 维对比矩阵（跳过内部 总表-联接agent）
    toc_entries.append((1, "part2", "第二篇 · 长期记忆代表论文 11 维对比矩阵（7 篇代表论文 + 认知补充）"))
    p2_matrix_html = render_markdown_to_html(
        MEMORY_MATRIX_MD, skip_h1=True, demote_by=1,
        skip_h2_keywords=("总表-联接agent",),
        id_prefix="p2-m", toc_collector=toc_entries, toc_h_levels=(2,),
    )
    part2_html = (
        '<section id="part2" class="part-section">'
        '<h2>第二篇：长期记忆代表论文 11 维对比矩阵</h2>'
        '<div class="tcolorbox box-note"><div class="box-title">原始素材来源</div>'
        '<p>完整整合 <code>long_term_memory_and_paper_matrix.md</code> 中 7 篇公开代表论文（CoALA、Mem0、Zep/Graphiti、MIRIX-2.0、ReasoningBank、REM、Memp）的全 11 维对照矩阵及三类记忆认知心理学补充说明。</p></div>'
        + p2_matrix_html
        + "</section>"
    )

    # 第三篇：11 份长期记忆 Excalidraw 笔记全集
    toc_entries.append((1, "part3", "第三篇 · 11 份长期记忆 Excalidraw 笔记全集（含 26 张原论文高清图与公式卡）"))
    mem_cards = []
    for i, n in enumerate(mem_notes, start=1):
        toc_entries.append((2, f"note-{n.slug}", f"3.{i:02d} {n.title}"))
        mem_cards.append(render_excalidraw_note_html(n, f"记忆 Excalidraw {i:02d}/{len(mem_notes):02d}"))
    part3_html = (
        '<section id="part3" class="part-section">'
        '<h2>第三篇：11 份长期记忆 Excalidraw 笔记全集（含 26 张原论文高清图与公式卡）</h2>'
        '<div class="tcolorbox box-note"><div class="box-title">原始素材来源</div>'
        '<p>直接解析 <code>slides/excalidraw_notes/memory/</code> 下全部 11 份 Excalidraw 笔记，完整嵌入原论文高清架构图、LaTeX 公式卡、全生命周期流水线与实测结论。</p></div>'
        + "\n".join(mem_cards)
        + "</section>"
    )

    # 第四篇：4 份混合交互与自进化 Benchmark Excalidraw 笔记全集
    toc_entries.append((1, "part4", "第四篇 · 4 份混合交互与自进化 Benchmark Excalidraw 笔记全集（含 11 张原论文高清图）"))
    rsi_cards = []
    for i, n in enumerate(rsi_notes, start=1):
        toc_entries.append((2, f"note-{n.slug}", f"4.{i:02d} {n.title}"))
        rsi_cards.append(render_excalidraw_note_html(n, f"混合与自进化 Excalidraw {i:02d}/{len(rsi_notes):02d}"))
    part4_html = (
        '<section id="part4" class="part-section">'
        '<h2>第四篇：4 份混合交互与自进化 Benchmark Excalidraw 笔记全集（含 11 张原论文高清图与公式卡）</h2>'
        '<div class="tcolorbox box-note"><div class="box-title">原始素材来源</div>'
        '<p>直接解析 <code>slides/excalidraw_notes/rsi/</code> 下全部 4 份 Excalidraw 笔记（Evo-Memory、EvoMemBench、Drift-Bench++、PAST-Bench），完整嵌入原论文架构图、形式化公式卡、评测管线与实证结论。</p></div>'
        + "\n".join(rsi_cards)
        + "</section>"
    )

    return "\n".join([part1_html, part2_html, part3_html, part4_html]), toc_entries


def assemble_html(body_html: str, toc_html: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="parchment">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>意图、记忆与混合交互 Benchmark 资料汇编</title>
<style>
  :root {{
    --bg: #FBF7F0;
    --paper: #FFFFFF;
    --ink: #1F2937;
    --navy: #1B365D;
    --blue: #2B6CB0;
    --teal: #0F766E;
    --coral: #C53030;
    --muted: #5A6577;
    --border: #D5DCE4;
    --code-bg: #F2ECE1;
    --thead-bg: #EEF2F7;
  }}
  [data-theme="github"] {{ --bg: #F6F8FA; --code-bg: #F6F8FA; }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0; background: var(--bg); color: var(--ink);
    font-family: "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif;
    font-size: 9pt; line-height: 1.52;
    -webkit-font-smoothing: antialiased;
  }}
  .toolbar {{
    position: sticky; top: 0; z-index: 50;
    display: flex; align-items: center; justify-content: space-between;
    padding: 8px 20px; background: rgba(255,255,255,0.96);
    border-bottom: 1px solid var(--border); font-size: 12px;
  }}
  .toolbar-left {{ font-weight: 700; color: var(--navy); }}
  .toolbar button {{
    border: 1px solid var(--border); background: #fff; color: var(--navy);
    padding: 4px 10px; border-radius: 5px; cursor: pointer; font-size: 12px; margin-left: 6px;
  }}
  .toolbar button.active {{ background: var(--navy); color: #fff; border-color: var(--navy); }}
  .page {{
    max-width: 1120px; margin: 18px auto 40px; padding: 30px 36px 40px;
    background: var(--paper); border: 1px solid var(--border);
    box-shadow: 0 2px 12px rgba(27,54,93,0.06);
  }}
  .cover-header {{
    border-top: 4px solid var(--navy); border-bottom: 1.6px solid var(--navy);
    padding: 16px 0 14px; margin-bottom: 16px;
  }}
  .cover-kicker {{ font-size: 8.5pt; letter-spacing: 1.4px; color: var(--blue); font-weight: 700; }}
  .cover-title {{ font-size: 20pt; font-weight: 700; color: var(--navy); margin: 4px 0 6px; }}
  .cover-sub {{ font-size: 10pt; color: var(--muted); margin: 0 0 8px; }}
  .cover-meta {{ display: flex; flex-wrap: wrap; gap: 16px; font-size: 8.4pt; color: var(--muted); }}

  /* 出版级两栏点线目录 */
  .toc-page {{
    background: #F9FBFD; border: 1px solid var(--border); border-top: 3px solid var(--navy);
    padding: 14px 18px 16px; margin: 10px 0 18px;
  }}
  .toc-header {{ display: flex; align-items: baseline; gap: 12px; border-bottom: 1px solid var(--border); padding-bottom: 6px; margin-bottom: 10px; }}
  .toc-header h2 {{ margin: 0; border: none; padding: 0; font-size: 13.5pt; color: var(--navy); }}
  .toc-kicker {{ font-size: 8pt; font-weight: 700; color: var(--blue); letter-spacing: 1.2px; }}
  .toc-tree {{ list-style: none; padding: 0; margin: 0; columns: 2; column-gap: 28px; }}
  .toc-tree li {{ break-inside: avoid; margin: 2.5px 0; }}
  .toc-tree li a {{ display: flex; align-items: baseline; text-decoration: none; color: var(--ink); }}
  .toc-tree li a:hover .toc-label {{ color: var(--blue); text-decoration: underline; }}
  .toc-l1 {{ margin-top: 8px !important; margin-bottom: 4px !important; }}
  .toc-l1 a {{ font-weight: 700; font-size: 8.8pt; color: var(--navy) !important; }}
  .toc-l2 {{ padding-left: 12px; }}
  .toc-l2 a {{ font-size: 8.1pt; color: #334155 !important; }}
  .toc-label {{ flex-shrink: 1; }}
  .toc-dots {{ flex: 1 1 auto; border-bottom: 1px dotted #94A3B8; margin: 0 6px; min-width: 12px; }}
  .toc-pg {{ flex-shrink: 0; font-variant-numeric: tabular-nums; font-weight: 700; color: var(--navy); min-width: 20px; text-align: right; }}

  h2 {{
    font-size: 14pt; font-weight: 700; color: var(--navy);
    border-bottom: 2px solid var(--navy); padding-bottom: 4px;
    margin: 20px 0 10px; break-after: avoid;
  }}
  h3 {{
    font-size: 11.2pt; font-weight: 700; color: var(--blue);
    margin: 14px 0 6px; break-after: avoid;
  }}
  h4 {{ font-size: 9.8pt; font-weight: 700; color: var(--navy); margin: 10px 0 5px; break-after: avoid; }}
  h5 {{ font-size: 9.2pt; font-weight: 700; color: #334155; margin: 8px 0 4px; break-after: avoid; }}
  p.prose {{ margin: 0 0 6px; text-align: justify; }}
  ul, ol {{ margin: 3px 0 8px 18px; padding: 0; }}
  li {{ margin-bottom: 3px; }}
  code {{
    font-family: "Cascadia Mono", Consolas, monospace;
    font-size: 7.8pt; background: var(--code-bg);
    border: 1px solid #E5DFD3; border-radius: 2px; padding: 0 3px; color: #1E293B;
  }}
  a {{ color: var(--blue); }}

  .tcolorbox {{
    border: 1px solid var(--border); border-left-width: 4px;
    padding: 7px 11px; margin: 8px 0 10px; background: #FAFBFD; font-size: 8.4pt;
  }}
  .tcolorbox .box-title {{ font-weight: 700; margin-bottom: 3px; font-size: 8.9pt; }}
  .tcolorbox p {{ margin: 0; }}
  .box-note {{ border-left-color: var(--navy); background: #F7F9FC; }}
  .box-note .box-title {{ color: var(--navy); }}
  .box-summary {{ border-left-color: var(--teal); background: #F3FBF9; }}
  .box-summary .box-title {{ color: var(--teal); }}
  .box-warn {{ border-left-color: var(--coral); background: #FFF8F8; }}
  .box-warn .box-title {{ color: var(--coral); }}

  table {{
    width: 100%; border-collapse: collapse; margin: 7px 0 11px;
    border-top: 1.5px solid var(--navy); border-bottom: 1.5px solid var(--navy);
    table-layout: auto; word-break: break-word;
  }}
  thead {{ display: table-header-group; }}
  th {{
    background: var(--thead-bg); color: var(--navy); font-weight: 700;
    text-align: left; padding: 4.5px 5.5px; border-bottom: 1px solid var(--navy);
  }}
  td {{ padding: 4px 5.5px; vertical-align: top; border-bottom: 0.5px solid #DCE3EC; }}
  tbody tr:nth-child(even) {{ background: #FAFBFD; }}
  tr {{ break-inside: avoid; }}
  .data-table {{ font-size: 8pt; line-height: 1.44; }}
  .compact-table {{ font-size: 7.4pt; line-height: 1.38; }}

  .note-card {{ border-top: 2px solid #CBD5E1; padding-top: 10px; margin: 14px 0 18px; }}
  .note-kicker {{ font-size: 7.8pt; color: var(--blue); font-weight: 700; letter-spacing: 0.5px; }}
  .note-header h3 {{ margin: 2px 0 4px; color: var(--navy); font-size: 11.8pt; }}
  .note-sub {{ margin: 0 0 8px; color: var(--muted); font-size: 8.3pt; }}
  .badge-row {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 6px 0 10px; }}
  .badge-chip {{
    border: 1px solid var(--border); border-left: 3.5px solid var(--blue);
    background: #F8FAFC; padding: 5px 8px; border-radius: 3px;
  }}
  .badge-t {{ font-weight: 700; color: var(--navy); font-size: 8.2pt; }}
  .badge-d {{ color: var(--muted); font-size: 7.6pt; margin-top: 1px; }}

  .figure-wrap {{
    margin: 8px 0 11px; padding: 6px 8px; border: 1px solid #E2E8F0;
    background: #FFFFFF; break-inside: avoid;
  }}
  .orig-fig {{ display: block; max-width: 100%; max-height: 92mm; width: auto; height: auto; margin: 0 auto; }}
  .figure-caption {{ margin: 5px 2px 1px; font-size: 7.9pt; line-height: 1.44; color: #374151; text-align: left; }}
  .figure-caption strong {{ color: var(--navy); }}
  .eq-wrap {{ margin: 6px 0 9px; text-align: center; break-inside: avoid; }}
  .eq-img {{ max-width: 100%; max-height: 22mm; width: auto; height: auto; border: 1px solid #E2E8F0; }}
  .pipe-sub {{ margin: 0 0 5px; font-size: 8pt; color: var(--muted); }}
  .muted-sm {{ font-size: 7.2pt; color: var(--muted); font-weight: 400; }}

  @page {{
    size: A4 landscape;
    margin: 9mm 9mm 12mm 9mm;
  }}
  @media print {{
    html, body {{ background: #FFFFFF !important; font-size: 8.4pt; line-height: 1.45; }}
    .toolbar {{ display: none !important; }}
    .page {{ max-width: 100%; margin: 0; padding: 0; border: none; box-shadow: none; background: #FFFFFF !important; }}
    .toc-page {{ break-after: page; }}
    .figure-wrap {{ padding: 4px 6px; margin: 6px 0 8px; }}
    .orig-fig {{ max-height: 82mm; }}
    code {{ background: #F4F6F8 !important; border-color: #DCE3EC !important; }}
  }}
</style>
</head>
<body>
  <div class="toolbar">
    <div class="toolbar-left">意图、记忆与混合交互 Benchmark 资料汇编</div>
    <div>
      <button id="btn-parchment" class="active" data-lavish-ui="true" onclick="setTheme('parchment')">暖阳米纸</button>
      <button id="btn-github" data-lavish-ui="true" onclick="setTheme('github')">GitHub 简洁</button>
    </div>
  </div>
  <main class="page">
    <header class="cover-header">
      <div class="cover-kicker">INTENT · MEMORY · HYBRID BENCHMARK COMPENDIUM</div>
      <h1 class="cover-title">意图、记忆与混合交互 Benchmark 资料汇编</h1>
      <p class="cover-sub">完整收录 11 个公开对话 Benchmark 实测全表、7 篇长期记忆代表论文 11 维对比矩阵，以及 15 份 Excalidraw 笔记与 37 张原论文高清图</p>
      <div class="cover-meta">
        <span><strong>版式</strong>：A4 横向（宽表与原论文图无裁切呈现 · 含精确页码目录与 PDF 侧边栏书签）</span>
        <span><strong>收录范围</strong>：纯公开 Benchmark 与代表论文实测资料（不含内部故事线与意图表达自研设计表）</span>
      </div>
    </header>

    {toc_html}
    {body_html}
  </main>
  <script>
    function setTheme(t) {{
      document.documentElement.setAttribute('data-theme', t);
      document.getElementById('btn-parchment').classList.toggle('active', t === 'parchment');
      document.getElementById('btn-github').classList.toggle('active', t === 'github');
    }}
  </script>
</body>
</html>
"""


def _render_chrome_pdf(html_path: pathlib.Path, pdf_path: pathlib.Path) -> None:
    cmd = [
        CHROME, "--headless=new", "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=180)


def _extract_anchor_pages(pdf_path: pathlib.Path, toc_entries: list[tuple[int, str, str]]) -> dict[str, int]:
    """直接读取 Chrome 写入 PDF 的 Named Destinations，100% 精确映射每个目录锚点到真实页码。"""
    doc = fitz.open(pdf_path)
    names = doc.resolve_names()
    page_map: dict[str, int] = {}
    for _, aid, _ in toc_entries:
        info = names.get(aid)
        if info and "page" in info:
            page_map[aid] = int(info["page"]) + 1
    doc.close()
    return page_map


def _inject_bookmarks_and_page_numbers(
    pdf_path: pathlib.Path,
    toc_entries: list[tuple[int, str, str]],
    page_map: dict[str, int],
) -> None:
    """向最终 PDF 写入原生侧边栏多级书签与页脚页码。"""
    doc = fitz.open(pdf_path)
    total = len(doc)

    # 1. 写入原生 PDF 侧边栏书签（Outline）
    outline: list[list] = [[1, "目录", 1]]
    for lvl, aid, title in toc_entries:
        pg = max(1, min(total, page_map.get(aid, 1)))
        outline.append([lvl, title, pg])
    doc.set_toc(outline)

    # 2. 每页底部居中/右下加轻量页码（纯英文数字避免字体嵌入体积膨胀）
    for idx, page in enumerate(doc, start=1):
        rect = page.rect
        footer_rect = fitz.Rect(rect.width - 110, rect.height - 24, rect.width - 24, rect.height - 8)
        page.insert_textbox(
            footer_rect,
            f"{idx} / {total}",
            fontsize=8.5,
            fontname="helv",
            color=(0.40, 0.45, 0.53),
            align=fitz.TEXT_ALIGN_RIGHT,
        )

    tmp_out = pdf_path.with_suffix(".stamped.pdf")
    doc.save(tmp_out, deflate=True, garbage=3)
    doc.close()
    shutil.move(tmp_out, pdf_path)


def main() -> None:
    body_html, toc_entries = build_body_and_toc()
    html_path = ROOT / "intent_memory_benchmark_insights.html"
    pdf_path = ROOT / "intent_memory_benchmark_insights.pdf"

    # Pass 1: 占位页码渲染，抓取真实精确页码
    toc_pass1 = build_toc_html(toc_entries, {})
    html_path.write_text(assemble_html(body_html, toc_pass1), encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        pass1_pdf = pathlib.Path(tmp) / "pass1.pdf"
        _render_chrome_pdf(html_path, pass1_pdf)
        page_map = _extract_anchor_pages(pass1_pdf, toc_entries)
    logger.info("Pass 1 mapped %d / %d TOC entries to exact pages.", len(page_map), len(toc_entries))

    # Pass 2: 回填精确页码重新排版
    toc_pass2 = build_toc_html(toc_entries, page_map)
    html_path.write_text(assemble_html(body_html, toc_pass2), encoding="utf-8")
    _render_chrome_pdf(html_path, pdf_path)

    # 复核 Pass 2 实际页码并写入原生书签与页脚
    final_map = _extract_anchor_pages(pdf_path, toc_entries)
    _inject_bookmarks_and_page_numbers(pdf_path, toc_entries, final_map)

    doc = fitz.open(pdf_path)
    blanks = [i + 1 for i, p in enumerate(doc) if len(p.get_text("text").strip()) < 25 and not p.get_images()]
    imgs = sum(len(p.get_images()) for p in doc)
    toc_count = len(doc.get_toc())
    logger.info(
        "Final PDF: %s (%d pages, %.2f MB, imgs=%d, bookmarks=%d, blanks=%s)",
        pdf_path.name, len(doc), pdf_path.stat().st_size / 1024 / 1024, imgs, toc_count, blanks,
    )
    doc.close()
    if blanks:
        raise RuntimeError(f"Blank pages found: {blanks}")

    if LAVISH_DIR.exists():
        shutil.copy2(pdf_path, LAVISH_DIR / pdf_path.name)
        logger.info("Synced PDF to %s", LAVISH_DIR)


if __name__ == "__main__":
    main()
