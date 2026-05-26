"""Converte relatorio.md em relatorio.pdf usando markdown + xhtml2pdf.

Esta abordagem e pura-Python e nao depende de pandoc ou LaTeX. O resultado tem
qualidade tipografica menor que pandoc+xelatex, mas atende aos requisitos do entregavel.
"""
from __future__ import annotations

import re
from pathlib import Path

import markdown
from xhtml2pdf import pisa

ROOT = Path(__file__).resolve().parent
SOURCE_MD = ROOT / "relatorio.md"
OUTPUT_PDF = ROOT / "relatorio.pdf"
OUTPUT_HTML = ROOT / "relatorio.html"

CSS = """
@page {
    size: A4;
    margin: 2cm;
    @frame footer_frame {
        -pdf-frame-content: footer_content;
        left: 50pt; width: 512pt; top: 800pt; height: 30pt;
    }
}
body { font-family: Helvetica, Arial, sans-serif; font-size: 10.5pt; line-height: 1.3; color: #1a1a1a; }
h1 { font-size: 18pt; color: #0b3b5c; margin-top: 14pt; margin-bottom: 8pt; padding-bottom: 3pt; border-bottom: 1pt solid #0b3b5c; }
h2 { font-size: 14pt; color: #0b3b5c; margin-top: 12pt; margin-bottom: 6pt; }
h3 { font-size: 12pt; color: #1a4b73; margin-top: 10pt; margin-bottom: 4pt; }
p  { text-align: justify; margin-bottom: 5pt; }
ul, ol { margin-left: 16pt; margin-bottom: 6pt; }
li { margin-bottom: 2pt; }
strong { color: #0b3b5c; }
code { font-family: Courier, monospace; background-color: #f4f4f4; padding: 1pt 3pt; font-size: 9pt; }
pre { font-family: Courier, monospace; background-color: #f4f4f4; padding: 6pt; font-size: 8.5pt; border: 1pt solid #ddd; }
blockquote { border-left: 3pt solid #0b3b5c; padding-left: 10pt; color: #444; font-style: italic; margin: 6pt 0; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0; font-size: 9.5pt; }
th, td { border: 0.5pt solid #999; padding: 3pt 5pt; text-align: left; }
th { background-color: #0b3b5c; color: white; }
img { max-width: 11cm; }
.figure-caption { font-size: 9pt; color: #555; text-align: center; margin-top: -3pt; margin-bottom: 8pt; }
.pagebreak { page-break-before: always; }
.cover { text-align: center; padding-top: 120pt; }
.cover h1 { border: none; font-size: 26pt; color: #0b3b5c; margin-bottom: 8pt; }
.cover .subtitle { font-size: 15pt; color: #555; margin-bottom: 60pt; }
.cover .authors { font-size: 12pt; line-height: 1.6; }
.cover .date { margin-top: 40pt; font-size: 11pt; color: #555; }
"""


def strip_frontmatter(text: str) -> tuple[dict, str]:
    """Remove YAML frontmatter e retorna metadados + corpo."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("---", 3)
    if end == -1:
        return {}, text
    block = text[3:end].strip()
    body = text[end + 3:].lstrip("\n")
    metadata: dict = {}
    current_key: str | None = None
    authors: list[str] = []
    for line in block.splitlines():
        if not line.strip():
            continue
        if line.startswith("  -"):
            authors.append(line.lstrip(" -").strip().strip('"'))
        elif ":" in line:
            key, _, value = line.partition(":")
            current_key = key.strip()
            value = value.strip().strip('"')
            metadata[current_key] = value
    if authors:
        metadata["author"] = authors
    return metadata, body


def build_cover(metadata: dict) -> str:
    authors = metadata.get("author", [])
    if isinstance(authors, str):
        authors = [authors]
    authors_html = "<br/>".join(authors)
    return f"""
<div class="cover">
    <h1>{metadata.get('title', '')}</h1>
    <div class="subtitle">{metadata.get('subtitle', '')}</div>
    <div class="authors">{authors_html}</div>
    <div class="date">{metadata.get('date', '')}</div>
</div>
<div class="pagebreak"></div>
"""


def transform_body(body: str) -> str:
    """Substitui \\newpage por divs com page-break e ajusta imagens."""
    body = body.replace("\\newpage", '<div class="pagebreak"></div>')
    return body


def md_to_html(text: str) -> str:
    extensions = ["tables", "fenced_code", "toc", "attr_list", "sane_lists"]
    html = markdown.markdown(text, extensions=extensions)
    return html


def render_pdf(html: str, output_path: Path) -> None:
    with output_path.open("wb") as fh:
        result = pisa.CreatePDF(html, dest=fh, encoding="utf-8")
    if result.err:
        raise RuntimeError(f"Falha ao gerar PDF (codigo {result.err})")


def main() -> None:
    raw = SOURCE_MD.read_text(encoding="utf-8")
    metadata, body = strip_frontmatter(raw)
    body = transform_body(body)
    body_html = md_to_html(body)
    cover_html = build_cover(metadata)

    full_html = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>{metadata.get('title', 'Relatorio')}</title>
<style>{CSS}</style></head>
<body>
{cover_html}
{body_html}
</body></html>"""

    OUTPUT_HTML.write_text(full_html, encoding="utf-8")
    render_pdf(full_html, OUTPUT_PDF)
    print(f"PDF gerado em: {OUTPUT_PDF} ({OUTPUT_PDF.stat().st_size / 1024:.1f} KB)")
    print(f"HTML intermediario em: {OUTPUT_HTML}")


if __name__ == "__main__":
    main()
