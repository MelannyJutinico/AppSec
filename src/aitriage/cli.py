"""Typer CLI: run, ingest, mcp-serve."""
from __future__ import annotations

import json
import logging
import os

# Silence HuggingFace / transformers noise BEFORE anything imports them.
# sentence-transformers (used by chromadb's embedding function) pulls in
# transformers, which prints a model load report for every instantiation and
# warns about missing HF tokens even for public models.
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
for _name in ("transformers", "sentence_transformers", "huggingface_hub"):
    logging.getLogger(_name).setLevel(logging.ERROR)

from pathlib import Path

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

load_dotenv()

app = typer.Typer(add_completion=False, help="AI-assisted SAST triage (SQLi / SSRF / Command Injection).")
console = Console()


@app.command()
def run(
    project: Path = typer.Option(..., "--project", "-p", exists=True, file_okay=False, help="Project root (Python code)."),
    findings: Path = typer.Option(..., "--findings", "-f", exists=True, dir_okay=False, help="findings.json path."),
    output: Path = typer.Option(Path("reports"), "--output", "-o", help="Output directory for reports."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Log each node transition."),
) -> None:
    """Run the triage pipeline and emit JSON + HTML reports."""
    from aitriage.graph import build_graph
    from aitriage.progress import ProgressTracker, set_tracker
    from aitriage.reporting import build_report, render_html, write_json
    from aitriage.schemas import FindingsFile

    console.print(f"[bold cyan]aitriage[/] triaging findings from [bold]{findings}[/] on project [bold]{project}[/]")

    from aitriage.rag.store import client as _rag_client, embedding_fn as _rag_embed
    _rag_client()
    _rag_embed()

    # Pre-parse findings so the progress tracker knows all rows up front.
    raw = json.loads(findings.read_text(encoding="utf-8"))
    findings_list = FindingsFile.model_validate(raw).vulnerabilities

    graph = build_graph()
    tracker = ProgressTracker(findings_list, console=console, verbose=verbose)
    set_tracker(tracker)

    try:
        with tracker:
            final_state = graph.invoke(
                {
                    "project_root": str(project.resolve()),
                    "findings_path": str(findings.resolve()),
                }
            )
    finally:
        set_tracker(None)

    results = final_state.get("results", [])
    if not results:
        console.print("[red]No results produced.[/]")
        raise typer.Exit(code=1)

    report = build_report(results)

    json_path = write_json(report, output / "report.json")
    html_path = render_html(report, output / "report.html")

    table = Table(title="Triage summary")
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    table.add_row("Total", str(report.summary.total))
    table.add_row("True Positive", str(report.summary.true_positive))
    table.add_row("False Positive", str(report.summary.false_positive))
    table.add_row("Uncertain", str(report.summary.uncertain))
    table.add_row("Escalated to Reviewer", str(report.summary.escalated_to_reviewer))
    console.print(table)
    console.print(f"[green]JSON:[/] {json_path}")
    console.print(f"[green]HTML:[/] {html_path}")


@app.command()
def ingest() -> None:
    """(Re)build the OWASP/CWE vectorstore from rag_docs/."""
    from aitriage.rag import ingest as do_ingest

    n = do_ingest()
    console.print(f"[green]Indexed {n} chunks into the vectorstore.[/]")


@app.command("mcp-serve")
def mcp_serve(
    http: int = typer.Option(
        0,
        "--http",
        metavar="PORT",
        help="Run over streamable-http on the given port (persistent server). "
        "If 0, runs over stdio (the default, for Claude Code et al.).",
    ),
) -> None:
    """Run the aitriage MCP server (exposes the 4 tools).

    Examples:
        aitriage mcp-serve                    # stdio (Claude Code)
        aitriage mcp-serve --http 8765        # persistent HTTP on :8765

    For the triage pipeline to reuse a persistent HTTP server, set
    ``AITRIAGE_MCP_URL=http://127.0.0.1:8765/mcp`` in the environment that
    runs ``aitriage run``.
    """
    from aitriage.mcp.server import main

    if http:
        console.print(
            f"[bold green]aitriage MCP[/] listening on http://127.0.0.1:{http}/mcp  "
            f"[dim](streamable-http)[/]"
        )
        main(transport="streamable-http", port=http)
    else:
        main(transport="stdio")


if __name__ == "__main__":
    app()
