# -*- coding: utf-8 -*-
"""One-click builder for telecom_benchmark_2page:
1) Render HTML + deck-model.json via official huawei-html-ppt/scripts/ppt.py
2) Inject clean compact typography tuning for dense high-substance technical slides
3) Export PDF via headless Edge & build native editable PPTX
4) Sync HTML / PDF / PPTX to .lavish/
"""
from __future__ import annotations

import logging
import pathlib
import re
import shutil
import subprocess
import sys

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE = pathlib.Path(__file__).resolve().parent
REPO = BASE.parent.parent
OUT = BASE / "output"
LAVISH = REPO / ".lavish"
PPT_PY = REPO / ".agents" / "skills" / "huawei-html-ppt" / "scripts" / "ppt.py"
REQ = BASE / "request.json"

DENSE_CSS = """<style id="telecom-dense-polish">
.slide { padding: 24px 36px 40px !important; }
.slide h1 { font-size: 25px !important; line-height: 1.25 !important; }
.head-rule { margin-top: 10px !important; }
.summary { margin-top: 11px !important; gap: 14px !important; }
.pair { min-height: 74px !important; }
.pair strong { width: 38px !important; font-size: 16px !important; padding: 6px !important; letter-spacing: 3px !important; }
.pair p { font-size: 14.8px !important; line-height: 1.42 !important; margin: 8px 11px !important; }
.body-grid { margin-top: 18px !important; gap: 18px !important; height: 492px !important; }
.frame { padding: 17px 14px 10px !important; border-color: #111111 !important; }
.frame h2 { top: -13px !important; font-size: 16.5px !important; line-height: 24px !important; padding: 0 7px !important; color: #C00000 !important; }
.compact-table table { border-collapse: collapse !important; border: 1.4px solid #111111 !important; }
.compact-table th { padding: 5px 7px !important; font-size: 13px !important; line-height: 1.28 !important; background: #FFFFFF !important; color: #111111 !important; border: 1px solid #111111 !important; border-top: 1.6px solid #111111 !important; border-bottom: 1.6px solid #111111 !important; font-weight: 700 !important; }
.compact-table td { padding: 5px 7px !important; font-size: 12.6px !important; line-height: 1.34 !important; background: #FFFFFF !important; color: #111111 !important; border: 1px solid #111111 !important; }
.compact-table tbody tr:last-child td { border-bottom: 1.6px solid #111111 !important; }
.compact-table .finding { font-size: 13px !important; line-height: 1.38 !important; margin: 8px 0 4px !important; padding-left: 10px !important; color: #111111 !important; }
.compact-table ul { padding-left: 18px !important; margin: 8px 0 2px !important; font-size: 13.2px !important; line-height: 1.38 !important; }
.compact-table li { margin-bottom: 5px !important; }
.hl { color: #C00000 !important; font-weight: 700 !important; }
</style>"""


def main() -> None:
    subprocess.run([sys.executable, str(PPT_PY), "render", str(REQ), str(OUT)], check=True)

    html_file = OUT / "电信评测数据集构建维度与构造方案.html"
    txt = html_file.read_text(encoding="utf-8")
    # Convert [[...]] emphasis markers to inline Huawei Red Bold spans (never <strong>, which collides with .pair strong!)
    txt = re.sub(r"\[\[(.*?)\]\]", r'<span class="hl">\1</span>', txt)
    if 'id="telecom-dense-polish"' not in txt:
        txt = txt.replace("</head>", DENSE_CSS + "\n</head>", 1)
    html_file.write_text(txt, encoding="utf-8")
    logger.info("Applied typography polish and red-bold highlights -> %s", html_file.name)

    edge = pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    if not edge.exists():
        edge = pathlib.Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")
    pdf_file = OUT / "电信评测数据集构建维度与构造方案.pdf"
    subprocess.run(
        [
            str(edge),
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_file}",
            html_file.as_uri(),
        ],
        check=True,
    )
    logger.info("Exported PDF -> %s (%d bytes)", pdf_file.name, pdf_file.stat().st_size)

    subprocess.run([sys.executable, str(BASE / "build_huawei_pptx.py")], check=True)

    if LAVISH.exists():
        shutil.copy2(html_file, LAVISH / "telecom_benchmark_2page_huawei_ppt.html")
        shutil.copy2(pdf_file, LAVISH / "telecom_benchmark_2page_huawei_ppt.pdf")
        logger.info("Synced HTML & PDF to %s", LAVISH)


if __name__ == "__main__":
    main()
