"""Render the HTML report via Jinja2, with Pygments for syntax highlighting."""
from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

from aitriage.config import Settings
from aitriage.schemas import Report


def _highlight_python(code: str, hl_lines: list[tuple[int, int]] | None = None) -> str:
    lines: set[int] = set()
    if hl_lines:
        for start, end in hl_lines:
            for i in range(start, end + 1):
                lines.add(i)
    formatter = HtmlFormatter(
        cssclass="src",
        linenos="inline",
        hl_lines=sorted(lines) if lines else [],
    )
    return highlight(code, PythonLexer(), formatter)


def _pygments_css() -> str:
    return HtmlFormatter(cssclass="src").get_style_defs(".src")


def render_html(report: Report, out_path: Path) -> Path:
    settings = Settings.load()
    env = Environment(
        loader=FileSystemLoader(str(settings.templates_path)),
        autoescape=select_autoescape(["html", "j2"]),
    )
    env.filters["py_highlight"] = _highlight_python

    tmpl = env.get_template("report.html.j2")
    html = tmpl.render(
        report=report,
        pygments_css=_pygments_css(),
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    return out_path
