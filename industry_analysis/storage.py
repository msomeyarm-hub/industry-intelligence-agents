"""Persistence helpers for generated industry analysis reports."""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import date
from pathlib import Path

from .models import IndustryAnalysisRun


DEFAULT_REPORT_BASE_DIR = Path("reports") / "industry-analysis"
MAX_PATH_PART_LENGTH = 80


def save_industry_analysis_run(
    run: IndustryAnalysisRun,
    base_dir: Path | str = DEFAULT_REPORT_BASE_DIR,
    today: date | None = None,
) -> Path:
    """Save one analysis run as request, agent results, final JSON, and Markdown."""

    report_dir = build_report_directory(run, Path(base_dir), today or date.today())
    report_dir.mkdir(parents=True, exist_ok=False)
    (report_dir / "request.json").write_text(
        _to_json(run.request.to_dict()),
        encoding="utf-8",
    )
    (report_dir / "agent-results.json").write_text(
        _to_json([result.to_dict() for result in run.agentResults]),
        encoding="utf-8",
    )
    (report_dir / "final-report.json").write_text(
        _to_json(run.report.to_dict()),
        encoding="utf-8",
    )
    (report_dir / "final-report.md").write_text(run.report.markdown, encoding="utf-8")
    run.reportDirectory = str(report_dir)
    return report_dir


def build_report_directory(
    run: IndustryAnalysisRun,
    base_dir: Path,
    today: date,
) -> Path:
    """Build a safe per-run report directory path."""

    request = run.request
    base_name = "_".join(
        [
            today.isoformat(),
            safe_path_part(request.industry),
            safe_path_part(request.region),
            safe_path_part(request.objective),
        ]
    )
    candidate = base_dir / base_name
    if not candidate.exists():
        return candidate
    index = 2
    while True:
        next_candidate = base_dir / f"{base_name}_{index}"
        if not next_candidate.exists():
            return next_candidate
        index += 1


def safe_path_part(value: str) -> str:
    """Replace characters that are unsafe in file names while keeping readable text."""

    normalized = unicodedata.normalize("NFKC", value).strip()
    normalized = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", normalized)
    normalized = re.sub(r"\s+", "_", normalized)
    normalized = normalized.strip("._ ")
    if not normalized:
        return "unknown"
    return normalized[:MAX_PATH_PART_LENGTH]


def _to_json(payload: object) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
