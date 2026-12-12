#!/usr/bin/env python3
"""Render the editable public Markdown paper and its linked figures to an A4 PDF."""
from __future__ import annotations
import re
import textwrap
import os
from pathlib import Path
os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1] / ".mplcache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "reports/final_research_paper.md"
OUTPUT = ROOT / "report/Austria_Final_Report_Public.pdf"
PAGE = (8.27, 11.69)


def inline_text(text: str) -> str:
    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    text = text.replace("**", "").replace("__", "")
    text = text.replace("`", "").replace("*", "")
    return text.strip()


def pdf_page(title: str = "Austria’s Labour Market in Transition"):
    fig = plt.figure(figsize=PAGE, facecolor="white")
    fig.text(0.085, 0.965, title, fontsize=8, color="#536273", va="top")
    fig.add_artist(plt.Line2D([0.085, 0.915], [0.947, 0.947], color="#CBD2D9", linewidth=0.7))
    return fig


def wrap_block(text: str, width: int) -> list[str]:
    return textwrap.wrap(text, width=width, break_long_words=True, break_on_hyphens=False) or [""]


def render_pdf() -> None:
    markdown = SOURCE.read_text(encoding="utf-8")
    lines = markdown.splitlines()
    title = inline_text(lines[0].lstrip("# ")) if lines else "Austria’s Labour Market in Transition"
    subtitle = inline_text(lines[1].lstrip("# ")) if len(lines) > 1 else ""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pages = []

    # Cover page.
    cover = plt.figure(figsize=PAGE, facecolor="white")
    cover.text(0.09, 0.78, title, fontsize=27, fontweight="bold", color="#19324A", va="top", wrap=True)
    cover.text(0.09, 0.68, subtitle, fontsize=17, color="#47627A", va="top", wrap=True)
    cover.add_artist(plt.Line2D([0.09, 0.91], [0.62, 0.62], color="#2D6A8A", linewidth=2))
    cover.text(0.09, 0.57, "Demographic ageing, labour shortages and skills mismatch", fontsize=12, color="#263746", va="top")
    cover.text(0.09, 0.50, "Public research edition · December 2026", fontsize=10, color="#536273", va="top")
    cover.text(0.09, 0.45, "Project author: trimanjotsingh10-creator", fontsize=10, color="#536273", va="top")
    cover.text(0.09, 0.22, "Descriptive analysis of Austria, with Germany, Switzerland and EU-27 comparisons where definitions are comparable.", fontsize=11, color="#263746", wrap=True, va="top")
    pages.append(cover)

    fig = pdf_page()
    y = 0.915
    bottom = 0.075
    height_pt = PAGE[1] * 72
    body_size = 9.0

    def new_page():
        nonlocal fig, y
        pages.append(fig)
        fig = pdf_page()
        y = 0.915

    def draw_text_block(text: str, size: float, color: str = "#202A33", weight: str = "normal", indent: float = 0.0, width: int = 104, after: float = 0.008):
        nonlocal y
        wrapped = wrap_block(text, width)
        step = size * 1.36 / height_pt
        required = len(wrapped) * step + after
        if y - required < bottom:
            new_page()
        for line in wrapped:
            fig.text(0.09 + indent, y, line, fontsize=size, color=color, fontweight=weight, va="top", linespacing=1.15)
            y -= step
        y -= after

    # Omit duplicated title lines already used on the cover; paragraphs flow across A4 pages.
    content = lines[2:]
    paragraph = []
    def flush_paragraph():
        nonlocal paragraph
        if paragraph:
            text = inline_text(" ".join(x.strip() for x in paragraph))
            if text:
                is_bullet = paragraph[0].lstrip().startswith(("- ", "* ")) or bool(re.match(r"^\s*\d+\.\s", paragraph[0]))
                if is_bullet:
                    text = "• " + text.lstrip("-* ")
                draw_text_block(text, body_size, indent=0.025 if is_bullet else 0.0, width=98 if is_bullet else 105, after=0.008)
            paragraph = []

    for raw in content:
        s = raw.strip()
        if not s:
            flush_paragraph()
            continue
        image = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", s)
        if image:
            flush_paragraph()
            caption = inline_text(image.group(1))
            image_path = (SOURCE.parent / image.group(2)).resolve()
            if not image_path.is_file():
                draw_text_block(f"[Figure unavailable: {caption}]", 9, color="#9B2C2C")
                continue
            fig_img = pdf_page()
            fig_img.text(0.09, 0.89, caption, fontsize=13, fontweight="bold", color="#19324A", va="top", wrap=True)
            ax = fig_img.add_axes([0.075, 0.16, 0.85, 0.67])
            ax.imshow(plt.imread(image_path))
            ax.axis("off")
            pages.append(fig)
            pages.append(fig_img)
            fig = pdf_page()
            y = 0.915
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)$", s)
        if heading:
            flush_paragraph()
            level = len(heading.group(1))
            text = inline_text(heading.group(2))
            if level <= 2:
                draw_text_block(text, 16 if level == 1 else 13.5, color="#19324A", weight="bold", width=80, after=0.014)
            elif level == 3:
                draw_text_block(text, 11.5, color="#2D5871", weight="bold", width=94, after=0.010)
            else:
                draw_text_block(text, 10.0, color="#2D5871", weight="bold", width=98, after=0.008)
            continue
        if s.startswith("```"):
            flush_paragraph()
            continue
        paragraph.append(raw)
    flush_paragraph()
    pages.append(fig)

    with PdfPages(OUTPUT, metadata={
        "Title": title + ": " + subtitle,
        "Author": "trimanjotsingh10-creator",
        "Subject": "Public edition of the Austria labour market research paper",
        "Keywords": "Austria, labour market, demographics, education, skills, productivity",
    }) as pdf:
        total = len(pages)
        for number, page in enumerate(pages, start=1):
            if number > 1:
                page.add_artist(plt.Line2D([0.085, 0.915], [0.055, 0.055], color="#CBD2D9", linewidth=0.6))
                page.text(0.085, 0.035, "Austria Labour Market Research · Public edition", fontsize=7, color="#657381", va="bottom")
            page.text(0.915, 0.035, f"{number} / {total}", fontsize=7, color="#657381", va="bottom", ha="right")
            pdf.savefig(page, bbox_inches="tight")
            plt.close(page)
    print(f"Wrote {OUTPUT} ({len(pages)} pages)")


if __name__ == "__main__":
    render_pdf()
