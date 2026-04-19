"""Typer CLI: run, ingest, mcp-serve."""
from __future__ import annotations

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
) -> None:
    """Run the triage pipeline and emit JSON + HTML reports."""
    from aitriage.graph import build_graph
    from aitriage.reporting import build_report, render_html, write_json

    console.print(f"[bold cyan]aitriage[/] triaging findings from [bold]{findings}[/] on project [bold]{project}[/]")

    from aitriage.rag.store import client as _rag_client
    _rag_client()

    graph = build_graph()
    final_state = graph.invoke(
        {
            "project_root": str(project.resolve()),
            "findings_path": str(findings.resolve()),
        }
    )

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
def mcp_serve() -> None:
    """Run the local MCP server over stdio (exposes the 4 aitriage tools)."""
    from aitriage.mcp.server import main

    main()


if __name__ == "__main__":
    app()
