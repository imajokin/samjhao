"""Turns docs/pitch-deck.md into a PDF with one slide per "#" or "##" heading.

The text stays real, selectable text (the reviewers read the words).

Run from the project folder:   python3 scripts/build_deck.py
It needs Google Chrome, which does the printing. Output: docs/Samjhao-pitch-deck.pdf
"""

import html
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "pitch-deck.md"
OUTPUT = ROOT / "docs" / "Samjhao-pitch-deck.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CSS = """
@page { size: 1280px 720px; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: -apple-system, "Helvetica Neue", Arial, "Noto Sans", sans-serif; color: #1b1b1f; }
.slide { width: 1280px; height: 720px; padding: 44px 64px 36px; page-break-after: always;
         background: #fffaf0; position: relative; overflow: hidden; }
.slide:last-child { page-break-after: auto; }
h1 { font-size: 92px; margin: 110px 0 0; color: #0b3d91; letter-spacing: -1px; }
h2 { font-size: 40px; margin: 0 0 14px; color: #0b3d91; padding-bottom: 10px; border-bottom: 5px solid #ffc233; }
p { font-size: 23px; line-height: 1.4; margin: 10px 0; }
p.lead { font-size: 28px; font-weight: 700; margin: 4px 0 12px; }
.title p { font-size: 26px; }
.title p.lead { font-size: 40px; color: #1b1b1f; margin: 8px 0 28px; }
ul, ol { margin: 8px 0; padding-left: 30px; }
li { font-size: 23px; line-height: 1.38; margin-bottom: 9px; }
li li { font-size: 21px; margin-bottom: 5px; }
blockquote { margin: 0 0 14px; padding: 12px 20px; background: #fff1c2; border-left: 8px solid #ffc233;
             font-size: 25px; font-weight: 600; line-height: 1.35; }
blockquote p { margin: 0; font-size: inherit; }
table { border-collapse: collapse; width: 100%; margin: 10px 0 12px; }
th, td { text-align: left; vertical-align: top; padding: 9px 12px; font-size: 21px; line-height: 1.32;
         border-bottom: 2px solid #d9d3c3; }
th { background: #0b3d91; color: #ffffff; }
code { font-family: Menlo, monospace; font-size: 0.9em; background: #efe9da; padding: 1px 6px; border-radius: 4px; }
.todo { background: #ffd6d6; color: #8a0000; font-weight: 700; padding: 2px 8px; border-radius: 4px; }
.foot { position: absolute; left: 64px; right: 64px; bottom: 16px; font-size: 15px; color: #6a6a75;
        display: flex; justify-content: space-between; }
.small p { font-size: 17px; color: #4a4a55; }
"""


def inline(text: str) -> str:
    """Bold, code, links and "to be added" markers inside one line."""
    text = html.escape(text, quote=False)
    text = re.sub(r"\[([A-Z][A-Z :,a-z]*TO BE ADDED[^\]]*)\]", r'<span class="todo">\1</span>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    return re.sub(r"(https?://[^\s<)]+)", r'<a href="\1" style="color:#0b3d91">\1</a>', text)


def body_html(lines: list[str]) -> str:
    """The inside of one slide."""
    out, stack, table = [], [], []

    def close_lists(depth: int = 0) -> None:
        while len(stack) > depth:
            out.append(f"</{stack.pop()}>")

    def flush_table() -> None:
        if not table:
            return
        rows = [[cell.strip() for cell in row.strip().strip("|").split("|")] for row in table]
        out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr>")
        for row in rows[2:]:
            out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>")
        out.append("</table>")
        table.clear()

    for line in lines:
        if line.startswith("|"):
            close_lists()
            table.append(line)
            continue
        flush_table()
        bullet = re.match(r"^(\s*)(-|\d+\.)\s+(.*)$", line)
        if bullet:
            depth = len(bullet.group(1)) // 2 + 1
            tag = "ol" if bullet.group(2) != "-" else "ul"
            close_lists(depth)
            while len(stack) < depth:
                stack.append(tag)
                out.append(f"<{tag}>")
            out.append(f"<li>{inline(bullet.group(3))}</li>")
        elif line.startswith(">"):
            close_lists()
            out.append(f"<blockquote><p>{inline(line.lstrip('> '))}</p></blockquote>")
        elif line.strip():
            close_lists()
            lead = re.fullmatch(r"\*\*(.+)\*\*", line.strip())
            if lead:
                out.append(f'<p class="lead">{inline(lead.group(1))}</p>')
            else:
                out.append(f"<p>{inline(line.strip())}</p>")
    flush_table()
    close_lists()
    return "\n".join(out)


def build_html(markdown: str) -> tuple[str, int]:
    slides, current = [], None
    for line in markdown.splitlines():
        heading = re.match(r"^(#{1,2})\s+(.*)$", line)
        if heading:
            current = {"level": len(heading.group(1)), "title": heading.group(2), "lines": []}
            slides.append(current)
        elif current is not None:
            current["lines"].append(line)

    pages = []
    for number, slide in enumerate(slides, start=1):
        if slide["level"] == 1:
            lines = slide["lines"]
            first = next((i for i, text in enumerate(lines) if text.strip()), None)
            if first is not None:
                lines[first] = f"**{lines[first].strip()}**"
            pages.append(f'<section class="slide title"><h1>{inline(slide["title"])}</h1>{body_html(lines)}</section>')
        else:
            foot = f'<div class="foot"><span>Samjhao · a voice tutor that listens</span><span>{number} / {len(slides)}</span></div>'
            pages.append(f'<section class="slide"><h2>{inline(slide["title"])}</h2>{body_html(slide["lines"])}{foot}</section>')
    page = f"<!doctype html><html lang='en'><meta charset='utf-8'><title>Samjhao pitch deck</title><style>{CSS}</style><body>{''.join(pages)}</body></html>"
    return page, len(slides)


def main() -> None:
    page, count = build_html(SOURCE.read_text(encoding="utf-8"))
    work = ROOT / "scripts" / "out"
    work.mkdir(exist_ok=True)
    html_file = work / "pitch-deck.html"
    html_file.write_text(page, encoding="utf-8")
    result = subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
         f"--print-to-pdf={OUTPUT}", html_file.as_uri()],
        capture_output=True, text=True,
    )
    if not OUTPUT.exists():
        print("Chrome could not make the PDF:", result.stderr[-400:])
        sys.exit(1)
    print(f"{count} slides -> {OUTPUT} ({OUTPUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
