"""Build the final Report object and serialise it to JSON."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from aitriage.config import Settings
from aitriage.schemas import FindingVerdict, Report, ReportSummary


def build_report(results: list[FindingVerdict]) -> Report:
    settings = Settings.load()

    ranked = sorted(results, key=lambda f: f.priority_score, reverse=True)
    for i, f in enumerate(ranked, start=1):
        f.priority_rank = i

    summary = ReportSummary(
        total=len(ranked),
        true_positive=sum(1 for f in ranked if f.verdict == "TRUE_POSITIVE"),
        false_positive=sum(1 for f in ranked if f.verdict == "FALSE_POSITIVE"),
        uncertain=sum(1 for f in ranked if f.verdict == "UNCERTAIN"),
        escalated_to_reviewer=sum(1 for f in ranked if f.escalated),
    )
    return Report(
        metadata={
            "tool": "aitriage",
            "version": "0.1.0",
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "model_fast": settings.model_fast,
            "model_deep": settings.model_deep,
            "confidence_threshold": settings.confidence_threshold,
        },
        summary=summary,
        findings=ranked,
    )


def write_json(report: Report, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return out_path
