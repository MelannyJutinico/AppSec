"""Live progress tracking for the triage pipeline.

A module-level singleton tracker is set before `graph.invoke` and read by the
`_process_finding` wrapper from worker threads. Access is serialised with a
lock so concurrent per-finding branches can update the Rich table safely.
"""
from __future__ import annotations

from threading import Lock
from typing import Optional

from rich.console import Console
from rich.live import Live
from rich.table import Table

from aitriage.schemas import Finding

_STAGE_LABEL = {
    "queued": "queued",
    "evidence": "evidence",
    "retrieve": "retrieve",
    "analyze": "analyze (LLM)",
    "review": "review (LLM)",
    "collect": "collect",
    "done": "done",
}

_VERDICT_STYLE = {
    "TRUE_POSITIVE": "[red]TP[/]",
    "FALSE_POSITIVE": "[green]FP[/]",
    "UNCERTAIN": "[yellow]?[/]",
}


class ProgressTracker:
    def __init__(self, findings: list[Finding], console: Console, verbose: bool = False):
        self.console = console
        self.verbose = verbose
        self.lock = Lock()
        self.rows: dict[str, dict] = {
            f.id: {
                "type": f.type,
                "stage": "queued",
                "verdict": None,
                "escalated": False,
            }
            for f in findings
        }
        self._live: Optional[Live] = None

    def _render(self) -> Table:
        table = Table(title="Triage progress", expand=False)
        table.add_column("ID", style="bold")
        table.add_column("Type")
        table.add_column("Stage")
        table.add_column("Verdict", justify="center")
        for fid, row in self.rows.items():
            stage = _STAGE_LABEL.get(row["stage"], row["stage"])
            if row["escalated"] and row["stage"] != "done":
                stage = f"{stage} [magenta](escalated)[/]"
            verdict = _VERDICT_STYLE.get(row["verdict"], "…") if row["verdict"] else "…"
            table.add_row(fid, row["type"], stage, verdict)
        return table

    def update(
        self,
        finding_id: str,
        *,
        stage: Optional[str] = None,
        verdict: Optional[str] = None,
        escalated: bool = False,
    ) -> None:
        if finding_id not in self.rows:
            return
        with self.lock:
            row = self.rows[finding_id]
            if stage is not None:
                row["stage"] = stage
            if verdict is not None:
                row["verdict"] = verdict
            if escalated:
                row["escalated"] = True
            if self._live is not None:
                self._live.update(self._render())
            if self.verbose:
                msg = f"[dim]{finding_id}[/] → {stage or row['stage']}"
                if verdict:
                    msg += f" → verdict={verdict}"
                self.console.log(msg)

    def __enter__(self) -> "ProgressTracker":
        self._live = Live(
            self._render(),
            console=self.console,
            refresh_per_second=8,
            transient=False,
        )
        self._live.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._live is not None:
            self._live.__exit__(exc_type, exc, tb)
            self._live = None


_current: Optional[ProgressTracker] = None


def set_tracker(tracker: Optional[ProgressTracker]) -> None:
    global _current
    _current = tracker


def get_tracker() -> Optional[ProgressTracker]:
    return _current
