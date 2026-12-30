# /// script
# requires-python = ">=3.12"
# dependencies = ["fpdf2>=2.8", "python-docx>=1.1"]
# ///
"""Render Markdown sources in data/docs_src/ into PDF/DOCX files in data/docs/,
and create the 3 broken files in data/broken/.

Run once (outputs are committed, so Docker never needs this):
    uv run data/build_docs.py

Source syntax: # / ## / ### headings, paragraphs, "- " bullets, "1. " items,
pipe tables, **bold**. In PDF sources a line "---pagebreak---" starts a new page,
so page numbers used in eval/cases.json stay stable.
Font: needs a TTF with Vietnamese glyphs. Defaults to macOS Arial; override with
FONT_REGULAR / FONT_BOLD / FONT_ITALIC env vars on other systems.
"""

from __future__ import annotations

import csv
import os
import re
import sys
from pathlib import Path

from docx import Document
from docx.shared import Pt
from fpdf import FPDF
from fpdf.fonts import FontFace

DATA = Path(__file__).resolve().parent
SRC, OUT, BROKEN = DATA / "docs_src", DATA / "docs", DATA / "broken"
PAGEBREAK = "---pagebreak---"
FONT_DIR = "/System/Library/Fonts/Supplemental"
FONTS = {
    "": os.getenv("FONT_REGULAR", f"{FONT_DIR}/Arial.ttf"),
    "B": os.getenv("FONT_BOLD", f"{FONT_DIR}/Arial Bold.ttf"),
    "I": os.getenv("FONT_ITALIC", f"{FONT_DIR}/Arial Italic.ttf"),
}

# ---------- tiny Markdown block parser (only the syntax writers were allowed) ----------

def parse_blocks(text: str) -> list[tuple[str, object]]:
    """Return a list of (kind, data). kinds: h1/h2/h3, p, ul, ol, table, pagebreak."""
    blocks: list[tuple[str, object]] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        s = line.strip()
        if not s:
            i += 1
            continue
        if s == PAGEBREAK:
            blocks.append(("pagebreak", None))
            i += 1
        elif m := re.match(r"^(#{1,3})\s+(.*)", s):
            blocks.append((f"h{len(m.group(1))}", m.group(2)))
            i += 1
        elif s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):  # skip --- row
                    rows.append(cells)
                i += 1
            blocks.append(("table", rows))
        elif re.match(r"^[-*]\s+", s):
            items = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*]\s+", "", lines[i]).strip())
                i += 1
            blocks.append(("ul", items))
        elif re.match(r"^\d+[.)]\s+", s):
            items = []
            while i < len(lines) and re.match(r"^\s*\d+[.)]\s+", lines[i]):
                items.append(lines[i].strip())  # keep original number
                i += 1
            blocks.append(("ol", items))
        else:
            para = [s]
            i += 1
            while i < len(lines):
                n = lines[i].strip()
                if not n or n == PAGEBREAK or re.match(r"^(#{1,3}\s|\||[-*]\s|\d+[.)]\s)", n):
                    break
                para.append(n)
                i += 1
            blocks.append(("p", " ".join(para)))
    return blocks


# ---------- PDF ----------

class Pdf(FPDF):
    def footer(self):
        self.set_y(-12)
        self.set_font("body", "", 8)
        self.cell(0, 8, f"Trang {self.page_no()}", align="C")


def render_pdf(src: Path, dest: Path) -> tuple[int, int]:
    """Return (pages_written, pages_expected)."""
    blocks = parse_blocks(src.read_text(encoding="utf-8"))
    pdf = Pdf(format="A4")
    pdf.set_margins(18, 16, 18)
    pdf.set_auto_page_break(True, margin=16)
    for style, path in FONTS.items():
        pdf.add_font("body", style, path)
    pdf.add_page()
    w = pdf.epw
    for kind, data in blocks:
        if kind == "pagebreak":
            pdf.add_page()
        elif kind in ("h1", "h2", "h3"):
            size = {"h1": 15, "h2": 12.5, "h3": 11}[kind]
            pdf.ln(2)
            pdf.set_font("body", "B", size)
            pdf.multi_cell(w, size * 0.5, data.replace("**", ""))
            pdf.ln(1)
        elif kind == "p":
            pdf.set_font("body", "", 10)
            pdf.multi_cell(w, 5, data, markdown=True)
            pdf.ln(1.5)
        elif kind in ("ul", "ol"):
            pdf.set_font("body", "", 10)
            for item in data:
                text = f"•  {item}" if kind == "ul" else item
                pdf.set_x(pdf.l_margin + 4)
                pdf.multi_cell(w - 4, 5, text, markdown=True)
            pdf.ln(1.5)
        elif kind == "table":
            pdf.set_font("body", "", 9)
            ncol = max(len(r) for r in data)
            rows = [r + [""] * (ncol - len(r)) for r in data]
            with pdf.table(
                line_height=5,
                headings_style=FontFace(emphasis="BOLD"),
                text_align="LEFT",
            ) as table:
                for r in rows:
                    row = table.row()
                    for c in r:
                        row.cell(c.replace("**", ""))
            pdf.ln(2)
    pdf.output(str(dest))
    expected = 1 + sum(1 for k, _ in blocks if k == "pagebreak")
    return pdf.page_no(), expected


# ---------- DOCX ----------

def add_runs(par, text: str) -> None:
    """Add text to a docx paragraph, turning **x** into bold runs."""
    for i, part in enumerate(re.split(r"\*\*", text)):
        if part:
            par.add_run(part).bold = i % 2 == 1


def render_docx(src: Path, dest: Path) -> None:
    doc = Document()
    doc.styles["Normal"].font.name = "Arial"
    doc.styles["Normal"].font.size = Pt(11)
    for kind, data in parse_blocks(src.read_text(encoding="utf-8")):
        if kind in ("h1", "h2", "h3"):
            doc.add_heading(data.replace("**", ""), level=int(kind[1]) - 1 if kind != "h1" else 0)
        elif kind == "p":
            add_runs(doc.add_paragraph(), data)
        elif kind == "ul":
            for item in data:
                add_runs(doc.add_paragraph(style="List Bullet"), item)
        elif kind == "ol":
            for item in data:  # keep the written number so references stay exact
                add_runs(doc.add_paragraph(), item)
        elif kind == "table":
            ncol = max(len(r) for r in data)
            t = doc.add_table(rows=len(data), cols=ncol)
            t.style = "Table Grid"
            for r, row in enumerate(data):
                for c, val in enumerate(row):
                    cell = t.cell(r, c)
                    cell.text = ""
                    add_runs(cell.paragraphs[0], val)
                    if r == 0:
                        for run in cell.paragraphs[0].runs:
                            run.bold = True
        # pagebreak lines are ignored in DOCX (chunked by heading instead)
    doc.save(str(dest))


# ---------- broken files for error tests ----------

def make_broken() -> None:
    BROKEN.mkdir(exist_ok=True)
    # 1) PDF header but truncated garbage body -> parser must fail
    (BROKEN / "corrupt.pdf").write_bytes(b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R" + b"\x00\xff" * 64)
    # 2) zero-byte file
    (BROKEN / "empty.txt").write_bytes(b"")
    # 3) unsupported extension (fake spreadsheet)
    (BROKEN / "unsupported.xlsx").write_bytes(b"PK\x03\x04 not a real workbook")


def main() -> int:
    rows = list(csv.DictReader((OUT / "manifest.csv").open(encoding="utf-8")))
    problems = []
    for row in rows:
        fmt, dest = row["format"], OUT / row["file"]
        if fmt in ("md", "txt"):
            if not dest.exists():
                problems.append(f"missing {dest.name}")
            continue
        src = SRC / (Path(row["file"]).stem + ".md")
        if not src.exists():
            problems.append(f"missing source {src.name}")
            continue
        if fmt == "pdf":
            got, want = render_pdf(src, dest)
            note = "" if got == want else f"  <-- page overflow: {got} pages, expected {want}"
            if note:
                problems.append(f"{dest.name}: {got} pages, expected {want}")
            print(f"pdf  {dest.name:24} {got} pages{note}")
        elif fmt == "docx":
            render_docx(src, dest)
            print(f"docx {dest.name}")
    make_broken()
    print("broken files -> data/broken/")
    if problems:
        print("\nPROBLEMS:\n  " + "\n  ".join(problems))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
