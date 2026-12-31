"""Command-line interface for CellTelemetryQA."""

import argparse
import json
import os
import sys

from celltelemetryqa.parser import parse_csv
from celltelemetryqa.validator import validate_telemetry
from celltelemetryqa.stats import compute_stats
from celltelemetryqa.report import build_report, write_json_report, write_markdown_report


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="CellTelemetryQA - energy storage telemetry data quality validator"
    )
    parser.add_argument(
        "--telemetry",
        required=True,
        help="Path to candidate telemetry CSV file",
    )
    parser.add_argument(
        "--manifest",
        required=True,
        help="Path to manifest JSON file",
    )
    parser.add_argument(
        "--baseline",
        default=None,
        help="Path to baseline telemetry CSV for comparison (optional)",
    )
    parser.add_argument(
        "--output-dir",
        default="ctqa_report",
        help="Directory to write report.json and report.md (default: ctqa_report)",
    )
    parser.add_argument(
        "--fail-on-issue",
        action="store_true",
        default=False,
        help="Exit with code 1 if any issues are found",
    )

    args = parser.parse_args(argv)

    # Validate inputs exist
    for label, path in [("telemetry", args.telemetry), ("manifest", args.manifest)]:
        if not os.path.isfile(path):
            sys.stderr.write(
                "ERROR: {} file not found: {}\n".format(label, path)
            )
            sys.exit(2)

    if args.baseline and not os.path.isfile(args.baseline):
        sys.stderr.write(
            "ERROR: baseline file not found: {}\n".format(args.baseline)
        )
        sys.exit(2)

    # Load manifest
    with open(args.manifest, encoding="utf-8") as fh:
        manifest = json.load(fh)

    # Parse telemetry
    candidate_records = parse_csv(args.telemetry)

    # Parse baseline if provided
    baseline_records = None
    if args.baseline:
        baseline_records = parse_csv(args.baseline)

    # Validate
    issues = validate_telemetry(candidate_records, manifest)

    # Stats
    candidate_stats = compute_stats(candidate_records)
    baseline_stats = compute_stats(baseline_records) if baseline_records else None

    # Build + write report
    report_dict = build_report(
        issues=issues,
        baseline_stats=baseline_stats,
        candidate_stats=candidate_stats,
        manifest=manifest,
        run_b_path=args.telemetry,
    )
    json_path = write_json_report(report_dict, args.output_dir)
    md_path = write_markdown_report(report_dict, args.output_dir)

    sys.stdout.write(
        "Report written: {} and {}\n".format(json_path, md_path)
    )
    sys.stdout.write(
        "Total issues found: {}\n".format(len(issues))
    )

    if args.fail_on_issue and issues:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
