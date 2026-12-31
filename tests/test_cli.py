"""Tests for celltelemetryqa.cli."""

import json
import os
import sys
import tempfile

import pytest

FIXTURE_DIR = os.path.join(
    os.path.dirname(__file__), "..", "celltelemetryqa", "fixtures"
)
RUN_A = os.path.join(FIXTURE_DIR, "run_a.csv")
RUN_B = os.path.join(FIXTURE_DIR, "run_b.csv")
MANIFEST = os.path.join(FIXTURE_DIR, "manifest.json")


def _run_cli(argv):
    """Run CLI main() and return SystemExit code."""
    from celltelemetryqa.cli import main
    with pytest.raises(SystemExit) as exc_info:
        main(argv)
    return exc_info.value.code


def test_produces_report():
    """CLI produces report.json and report.md in output dir."""
    with tempfile.TemporaryDirectory() as tmpdir:
        code = _run_cli([
            "--telemetry", RUN_B,
            "--manifest", MANIFEST,
            "--output-dir", tmpdir,
        ])
        assert os.path.isfile(os.path.join(tmpdir, "report.json"))
        assert os.path.isfile(os.path.join(tmpdir, "report.md"))


def test_exit_0_clean():
    """CLI exits 0 when run_a (clean) is given even with --fail-on-issue."""
    with tempfile.TemporaryDirectory() as tmpdir:
        code = _run_cli([
            "--telemetry", RUN_A,
            "--manifest", MANIFEST,
            "--output-dir", tmpdir,
            "--fail-on-issue",
        ])
        assert code == 0


def test_exit_1_issues():
    """CLI exits 1 when run_b (has issues) with --fail-on-issue."""
    with tempfile.TemporaryDirectory() as tmpdir:
        code = _run_cli([
            "--telemetry", RUN_B,
            "--manifest", MANIFEST,
            "--output-dir", tmpdir,
            "--fail-on-issue",
        ])
        assert code == 1


def test_exit_0_issues_no_flag():
    """CLI exits 0 even when issues exist if --fail-on-issue not set."""
    with tempfile.TemporaryDirectory() as tmpdir:
        code = _run_cli([
            "--telemetry", RUN_B,
            "--manifest", MANIFEST,
            "--output-dir", tmpdir,
        ])
        assert code == 0


def test_missing_file_exits_nonzero():
    """CLI exits non-zero when telemetry file does not exist."""
    with tempfile.TemporaryDirectory() as tmpdir:
        code = _run_cli([
            "--telemetry", os.path.join(tmpdir, "nonexistent.csv"),
            "--manifest", MANIFEST,
            "--output-dir", tmpdir,
        ])
        assert code != 0


def test_report_has_stats():
    """report.json contains candidate_stats with channel entries."""
    with tempfile.TemporaryDirectory() as tmpdir:
        _run_cli([
            "--telemetry", RUN_B,
            "--manifest", MANIFEST,
            "--output-dir", tmpdir,
        ])
        with open(os.path.join(tmpdir, "report.json"), encoding="utf-8") as fh:
            report = json.load(fh)
        assert "candidate_stats" in report
        assert len(report["candidate_stats"]) > 0


def test_baseline_included_in_report():
    """With --baseline, report.json contains baseline_stats."""
    with tempfile.TemporaryDirectory() as tmpdir:
        _run_cli([
            "--telemetry", RUN_B,
            "--manifest", MANIFEST,
            "--baseline", RUN_A,
            "--output-dir", tmpdir,
        ])
        with open(os.path.join(tmpdir, "report.json"), encoding="utf-8") as fh:
            report = json.load(fh)
        assert report["baseline_stats"]
        assert len(report["baseline_stats"]) > 0


def test_report_total_issues_field():
    """report.json has total_issues field that matches issues list length."""
    with tempfile.TemporaryDirectory() as tmpdir:
        _run_cli([
            "--telemetry", RUN_B,
            "--manifest", MANIFEST,
            "--output-dir", tmpdir,
        ])
        with open(os.path.join(tmpdir, "report.json"), encoding="utf-8") as fh:
            report = json.load(fh)
        assert report["total_issues"] == len(report["issues"])


def test_markdown_report_has_issues_section():
    """report.md contains the Issues section."""
    with tempfile.TemporaryDirectory() as tmpdir:
        _run_cli([
            "--telemetry", RUN_B,
            "--manifest", MANIFEST,
            "--output-dir", tmpdir,
        ])
        with open(os.path.join(tmpdir, "report.md"), encoding="utf-8") as fh:
            content = fh.read()
        assert "## Issues" in content
