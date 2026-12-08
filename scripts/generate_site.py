#!/usr/bin/env python3
"""Generate course GitHub Pages index.html and HTML-rendered markdown labs."""

from __future__ import annotations

import argparse
import html
import re
from pathlib import Path


def strip_frontmatter(text: str) -> str:
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return "\n".join(lines[i + 1 :])
    return text


def extract_deck_titles(md_path: Path) -> tuple[str, str]:
    raw = md_path.read_text(encoding="utf-8")
    body = strip_frontmatter(raw)
    h1 = ""
    h2 = ""
    for line in body.splitlines():
        s = line.strip()
        if not h1 and s.startswith("# "):
            h1 = s[2:].strip()
        elif not h2 and s.startswith("## "):
            h2 = s[3:].strip()
        if h1 and h2:
            break
    if not h1:
        h1 = md_path.stem.replace("_", " ")
    return h1, h2


def inline_md(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    escaped = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+|[^)]+)\)",
        lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>',
        escaped,
    )
    return escaped


def md_to_html(md_text: str) -> str:
    """Lightweight standard-library Markdown to HTML converter."""
    lines = strip_frontmatter(md_text).splitlines()
    out: list[str] = []
    in_ul = False
    in_ol = False
    in_code = False
    table_rows: list[str] = []
    para_buf: list[str] = []

    def flush_para() -> None:
        nonlocal para_buf
        if para_buf:
            out.append(f"<p>{inline_md(' '.join(para_buf))}</p>")
            para_buf = []

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    def flush_table() -> None:
        nonlocal table_rows
        if not table_rows:
            return
        rows = [
            [c.strip() for c in r.strip().strip("|").split("|")]
            for r in table_rows
        ]
        table_rows = []
        if len(rows) >= 2 and all(re.match(r"^:?-{2,}:?$", c) for c in rows[1] if c):
            header = rows[0]
            body = rows[2:]
        else:
            header = rows[0]
            body = rows[1:]
        out.append("<table><thead><tr>")
        for cell in header:
            out.append(f"<th>{inline_md(cell)}</th>")
        out.append("</tr></thead><tbody>")
        for row in body:
            out.append("<tr>")
            for cell in row:
                out.append(f"<td>{inline_md(cell)}</td>")
            out.append("</tr>")
        out.append("</tbody></table>")

    for line in lines:
        stripped = line.strip()

        if stripped.startswith("```"):
            flush_para()
            close_lists()
            flush_table()
            if not in_code:
                out.append("<pre><code>")
                in_code = True
            else:
                out.append("</code></pre>")
                in_code = False
            continue

        if in_code:
            out.append(html.escape(line))
            continue

        if stripped.startswith("|") and stripped.endswith("|"):
            flush_para()
            close_lists()
            table_rows.append(stripped)
            continue
        flush_table()

        if not stripped:
            flush_para()
            close_lists()
            continue

        if stripped == "---":
            flush_para()
            close_lists()
            out.append("<hr />")
            continue

        m_head = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_head:
            flush_para()
            close_lists()
            lvl = len(m_head.group(1))
            out.append(f"<h{lvl}>{inline_md(m_head.group(2))}</h{lvl}>")
            continue

        m_ul = re.match(r"^[-*]\s+(.*)$", stripped)
        if m_ul:
            flush_para()
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{inline_md(m_ul.group(1))}</li>")
            continue

        m_ol = re.match(r"^\d+\.\s+(.*)$", stripped)
        if m_ol:
            flush_para()
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{inline_md(m_ol.group(1))}</li>")
            continue

        close_lists()
        para_buf.append(stripped)

    flush_para()
    close_lists()
    flush_table()
    if in_code:
        out.append("</code></pre>")
    return "\n".join(out)


COMMON_CSS = """
:root {
  --upol-blue: #006BAB;
  --upol-slate: #44546A;
  --upol-gray: #6C6D70;
  --upol-light: #E7E6E6;
  --upol-surface: #F5F8FA;
  --upol-accent: #ED7D31;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: 'Calibri', 'Segoe UI', system-ui, -apple-system, sans-serif;
  font-size: 17px;
  line-height: 1.55;
  color: #1f2933;
  background: #f7f9fb;
}
header.topbar {
  background: var(--upol-blue);
  color: #fff;
  border-bottom: 5px solid var(--upol-accent);
  padding: 28px 20px;
}
header.topbar .wrap {
  max-width: 1020px;
  margin: 0 auto;
}
header.topbar nav {
  font-size: 14px;
  margin-bottom: 8px;
  opacity: 0.92;
}
header.topbar nav a {
  color: #fff;
  text-decoration: none;
  margin-right: 16px;
}
header.topbar nav a:hover { text-decoration: underline; }
header.topbar h1 {
  margin: 0;
  font-size: 32px;
  font-weight: 700;
}
header.topbar p.sub {
  margin: 6px 0 0 0;
  color: #e6f2fa;
  font-size: 16px;
}
main {
  max-width: 1020px;
  margin: 28px auto 48px auto;
  padding: 0 20px;
}
.card {
  background: #fff;
  border: 1px solid #dde4eb;
  border-radius: 8px;
  padding: 24px 28px;
  margin-bottom: 24px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}
h2 {
  color: var(--upol-blue);
  margin-top: 0;
  border-bottom: 2px solid var(--upol-light);
  padding-bottom: 8px;
  font-size: 22px;
}
h3 { color: var(--upol-slate); font-size: 18px; }
table {
  width: 100%;
  border-collapse: collapse;
  margin: 12px 0;
  font-size: 15px;
}
th {
  background: var(--upol-blue);
  color: #fff;
  text-align: left;
  padding: 9px 12px;
}
td {
  padding: 9px 12px;
  border-bottom: 1px solid #e2e8f0;
  vertical-align: top;
}
tr:nth-child(even) td { background: var(--upol-surface); }
.btn {
  display: inline-block;
  padding: 4px 10px;
  border-radius: 5px;
  text-decoration: none;
  font-size: 13px;
  font-weight: 600;
  margin: 2px 4px 2px 0;
  border: 1px solid var(--upol-blue);
  color: var(--upol-blue);
  background: #fff;
}
.btn-primary {
  background: var(--upol-blue);
  color: #fff;
}
.btn:hover { opacity: 0.88; }
footer {
  max-width: 1020px;
  margin: 0 auto 36px auto;
  padding: 0 20px;
  font-size: 14px;
  color: var(--upol-gray);
}
code {
  background: #eef3f7;
  padding: 2px 5px;
  border-radius: 4px;
  font-size: 0.9em;
}
@media print {
  header.topbar, .no-print { display: none; }
  body { background: #fff; }
  .card { border: none; box-shadow: none; padding: 0; }
}
"""


def build_site(args: argparse.Namespace) -> None:
    repo_dir = Path(args.repo_dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    lang = args.lang.lower()

    labels = {
        "cs": {
            "catalog": "← Všechny kurzy (chemdatalab)",
            "repo": "GitHub repozitář",
            "lectures": "Přednášky",
            "deck": "Téma",
            "formats": "Materiály",
            "view_html": "Prohlížet (HTML)",
            "labs": "Cvičení a pracovní listy",
            "applets": "Interaktivní applety",
            "syllabus": "Sylabus a informace ke kurzu",
            "colab": "Otevřít v Google Colab",
            "open_web": "Zobrazit HTML",
            "raw_md": "Markdown (.md)",
            "download": "Stáhnout",
            "back_course": "← Zpět na přehled kurzu",
            "license": "Texty a přednášky: CC BY 4.0 · Kód a notebooky: MIT · Chemical Data Lab, PřF UPOL",
        },
        "en": {
            "catalog": "← All courses (chemdatalab)",
            "repo": "GitHub repository",
            "lectures": "Lectures",
            "deck": "Topic",
            "formats": "Materials",
            "view_html": "View slides (HTML)",
            "labs": "Workshops & Labs",
            "applets": "Interactive Applets",
            "syllabus": "Course Syllabus & Overview",
            "colab": "Open in Google Colab",
            "open_web": "View HTML",
            "raw_md": "Markdown (.md)",
            "download": "Download",
            "back_course": "← Back to course overview",
            "license": "Slides & text: CC BY 4.0 · Code & notebooks: MIT · Chemical Data Lab, UPOL",
        },
    }[lang if lang in ("cs", "en") else "cs"]

    # 1. Slides table
    slides_dir = repo_dir / "slides"
    slide_files = sorted(slides_dir.glob("*.md")) if slides_dir.exists() else []
    slide_rows: list[str] = []
    for idx, md_file in enumerate(slide_files, start=1):
        h1, h2 = extract_deck_titles(md_file)
        stem = md_file.stem
        title_html = f"<strong>{html.escape(h1)}</strong>"
        if h2 and h2 != h1:
            title_html += f"<br /><span style='color:#6C6D70;font-size:14px'>{html.escape(h2)}</span>"
        links = [
            f'<a class="btn btn-primary" href="slides/{html.escape(stem)}.html">{labels["view_html"]}</a>',
            f'<a class="btn" href="slides/{html.escape(stem)}.pdf">PDF</a>',
            f'<a class="btn" href="slides/{html.escape(stem)}.pptx">PPTX</a>',
        ]
        slide_rows.append(
            f"<tr><td>{idx}</td><td>{title_html}</td><td>{''.join(links)}</td></tr>"
        )

    # 2. Labs
    labs_src = repo_dir / "labs"
    labs_out = out_dir / "labs"
    lab_items: list[str] = []
    if labs_src.exists():
        lab_files = sorted(p for p in labs_src.iterdir() if p.is_file() and p.name != ".gitkeep")
        if lab_files:
            labs_out.mkdir(parents=True, exist_ok=True)
        for lf in lab_files:
            if lf.suffix.lower() == ".ipynb":
                colab_url = f"https://colab.research.google.com/github/{args.github_repo}/blob/main/labs/{lf.name}"
                lab_items.append(
                    f"<li><strong>{html.escape(lf.stem)}</strong> — "
                    f'<a class="btn btn-primary" href="{html.escape(colab_url)}">{labels["colab"]}</a> '
                    f'<a class="btn" href="labs/{html.escape(lf.name)}">{labels["download"]} (.ipynb)</a></li>'
                )
            elif lf.suffix.lower() == ".md":
                rendered_body = md_to_html(lf.read_text(encoding="utf-8"))
                lab_html = f"""<!doctype html>
<html lang="{html.escape(lang)}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{html.escape(lf.stem)} — {html.escape(args.course_code)}</title>
<style>{COMMON_CSS}</style>
</head>
<body>
<header class="topbar">
  <div class="wrap">
    <nav><a href="../index.html">{labels["back_course"]}</a></nav>
    <h1>{html.escape(args.course_title)}</h1>
    <p class="sub">{html.escape(lf.stem)}</p>
  </div>
</header>
<main><div class="card">{rendered_body}</div></main>
<footer>{labels["license"]}</footer>
</body>
</html>"""
                (labs_out / f"{lf.stem}.html").write_text(lab_html, encoding="utf-8")
                lab_items.append(
                    f"<li><strong>{html.escape(lf.stem)}</strong> — "
                    f'<a class="btn btn-primary" href="labs/{html.escape(lf.stem)}.html">{labels["open_web"]}</a> '
                    f'<a class="btn" href="labs/{html.escape(lf.name)}">{labels["raw_md"]}</a></li>'
                )
            else:
                lab_items.append(
                    f'<li><a href="labs/{html.escape(lf.name)}">{html.escape(lf.name)}</a></li>'
                )

    # 3. Applets
    applets_src = repo_dir / "applets"
    applet_items: list[str] = []
    if applets_src.exists():
        for af in sorted(applets_src.glob("*.html")):
            applet_items.append(
                f'<li><a class="btn btn-primary" href="applets/{html.escape(af.name)}">{html.escape(af.stem)}</a></li>'
            )

    # 4. Syllabus / README
    readme_path = repo_dir / "README.md"
    readme_html = (
        md_to_html(readme_path.read_text(encoding="utf-8"))
        if readme_path.exists()
        else ""
    )

    sections: list[str] = []
    if slide_rows:
        sections.append(
            f"""<section class="card">
<h2>{labels["lectures"]}</h2>
<table>
  <thead><tr><th>#</th><th>{labels["deck"]}</th><th>{labels["formats"]}</th></tr></thead>
  <tbody>{''.join(slide_rows)}</tbody>
</table>
</section>"""
        )
    if lab_items:
        sections.append(
            f"""<section class="card">
<h2>{labels["labs"]}</h2>
<ul>{''.join(lab_items)}</ul>
</section>"""
        )
    if applet_items:
        sections.append(
            f"""<section class="card">
<h2>{labels["applets"]}</h2>
<ul>{''.join(applet_items)}</ul>
</section>"""
        )
    if readme_html:
        sections.append(
            f"""<section class="card">
<h2>{labels["syllabus"]}</h2>
{readme_html}
</section>"""
        )

    page_html = f"""<!doctype html>
<html lang="{html.escape(lang)}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{html.escape(args.course_code)} — {html.escape(args.course_title)}</title>
<style>{COMMON_CSS}</style>
</head>
<body>
<header class="topbar">
  <div class="wrap">
    <nav>
      <a href="https://chemdatalab.github.io/teaching/">{labels["catalog"]}</a>
      <a href="https://github.com/{html.escape(args.github_repo)}">{labels["repo"]}</a>
    </nav>
    <h1>{html.escape(args.course_title)}</h1>
    <p class="sub">{html.escape(args.course_code)} · Chemical Data Lab</p>
  </div>
</header>
<main>
{''.join(sections)}
</main>
<footer>{labels["license"]}</footer>
</body>
</html>
"""
    (out_dir / "index.html").write_text(page_html, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--course-code", required=True)
    parser.add_argument("--course-title", required=True)
    parser.add_argument("--github-repo", required=True)
    parser.add_argument("--lang", default="cs")
    args = parser.parse_args()
    build_site(args)


if __name__ == "__main__":
    main()
