"""Command line entry point for industry intelligence analysis."""

from __future__ import annotations

import argparse
import json
import logging

from .models import AnalysisRequest
from .service import run_industry_analysis
from .storage import DEFAULT_REPORT_BASE_DIR


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="industry-analysis",
        description="Generate a mockable multi-agent industry analysis report.",
    )
    parser.add_argument("--industry", required=True, help="業界名。例: 生成AI SaaS")
    parser.add_argument("--region", required=True, help="対象地域。例: 日本")
    parser.add_argument("--objective", required=True, help="分析目的。例: 新規事業参入判断")
    parser.add_argument("--timeframe", help="任意の分析期間。例: 直近12ヶ月")
    parser.add_argument(
        "--focus-area",
        action="append",
        default=[],
        help="重点領域。複数回指定できます。例: --focus-area 競合",
    )
    parser.add_argument(
        "--focus-areas",
        help="カンマ区切りの重点領域。例: 競合,規制,市場規模",
    )
    parser.add_argument(
        "--format",
        choices=["markdown", "json", "both"],
        default="both",
        help="標準出力に出す形式。",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_REPORT_BASE_DIR),
        help=(
            "保存先ルート。配下に日付・業界・地域・目的のディレクトリを作ります。"
            f"既定値: {DEFAULT_REPORT_BASE_DIR}"
        ),
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="指定するとレポートを保存せず、標準出力だけにします。",
    )
    parser.add_argument(
        "--request-id",
        help="ログや保存ファイル名に使う任意のrequestId。",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = build_parser().parse_args(argv)
    request = AnalysisRequest(
        industry=args.industry,
        region=args.region,
        objective=args.objective,
        timeframe=args.timeframe,
        focusAreas=_parse_focus_areas(args.focus_area, args.focus_areas),
        saveReport=not args.no_save,
    )
    run = run_industry_analysis(
        request,
        saveReport=not args.no_save,
        reports_root=args.output_dir,
        request_id=args.request_id,
    )
    if run.reportDirectory:
        logging.info("reportDirectory=%s", run.reportDirectory)
    if args.format in {"markdown", "both"}:
        print(run.report.markdown)
    if args.format == "both":
        print("\n--- JSON ---\n")
    if args.format in {"json", "both"}:
        print(json.dumps(run.to_dict(), ensure_ascii=False, indent=2))
    return 0


def _parse_focus_areas(repeated: list[str], comma_separated: str | None) -> list[str]:
    values = list(repeated)
    if comma_separated:
        values.extend(comma_separated.split(","))
    return [value.strip() for value in values if value.strip()]


if __name__ == "__main__":
    raise SystemExit(main())
