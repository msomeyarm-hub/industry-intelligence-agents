"""Application service entry points for CLI or future API layers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .agents import LeaderAgent
from .models import AnalysisRequest, IndustryAnalysisRun
from .storage import DEFAULT_REPORT_BASE_DIR, save_industry_analysis_run


def run_industry_analysis(
    request_data: AnalysisRequest | dict[str, Any],
    saveReport: bool | None = None,
    reports_root: Path | str = DEFAULT_REPORT_BASE_DIR,
    request_id: str | None = None,
    leader: LeaderAgent | None = None,
) -> IndustryAnalysisRun:
    """Run an analysis and optionally save it for CLI or API callers."""

    request = (
        request_data
        if isinstance(request_data, AnalysisRequest)
        else AnalysisRequest.from_dict(request_data)
    )
    should_save = request.saveReport if saveReport is None else saveReport
    run = (leader or LeaderAgent()).run(request, request_id=request_id)
    if should_save:
        save_industry_analysis_run(run, base_dir=reports_root)
    return run
