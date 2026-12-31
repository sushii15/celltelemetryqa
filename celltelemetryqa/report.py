"""Generate JSON and Markdown quality reports."""

import json
import os


def _safe_float(val):
    """Return float or None, never NaN in JSON output."""
    if val is None:
        return None
    try:
        f = float(val)
        # JSON does not support NaN; convert to None
        if f != f:  # NaN check without math import
            return None
        return f
    except (TypeError, ValueError):
        return None


def build_report(issues, baseline_stats, candidate_stats, manifest, run_b_path):
    """
    Build a dict representing the quality report.

    Parameters
    ----------
    issues : list of TelemetryIssue
    baseline_stats : dict channel -> ChannelStats  (may be None if no baseline)
    candidate_stats : dict channel -> ChannelStats
    manifest : dict
    run_b_path : str  path to the validated telemetry file

    Returns
    -------
    dict
    """
    issue_list = [i.to_dict() for i in issues]

    candidate_stats_dict = {}
    for ch, cs in candidate_stats.items():
        d = cs.to_dict()
        d["mean"] = _safe_float(d["mean"])
        d["min"] = _safe_float(d["min"])
        d["max"] = _safe_float(d["max"])
        d["std"] = _safe_float(d["std"])
        candidate_stats_dict[ch] = d

    baseline_stats_dict = {}
    if baseline_stats:
        for ch, cs in baseline_stats.items():
            d = cs.to_dict()
            d["mean"] = _safe_float(d["mean"])
            d["min"] = _safe_float(d["min"])
            d["max"] = _safe_float(d["max"])
            d["std"] = _safe_float(d["std"])
            baseline_stats_dict[ch] = d

    report = {
        "manifest_run_id": manifest.get("run_id", ""),
        "telemetry_file": run_b_path,
        "total_issues": len(issue_list),
        "issues": issue_list,
        "candidate_stats": candidate_stats_dict,
        "baseline_stats": baseline_stats_dict,
    }
    return report


def write_json_report(report_dict, output_dir):
    """Write report.json to output_dir."""
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "report.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(report_dict, fh, indent=2)
    return path


def _issue_rows(issues):
    if not issues:
        return "No issues detected.\n"
    lines = []
    lines.append("| record_id | timestamp_ms | channel | issue_type | description |")
    lines.append("|-----------|-------------|---------|------------|-------------|")
    for iss in issues:
        desc = iss["description"].replace("|", r"\|")
        lines.append(
            "| {} | {} | {} | {} | {} |".format(
                iss["record_id"],
                iss["timestamp_ms"],
                iss["channel"],
                iss["issue_type"],
                desc,
            )
        )
    return "\n".join(lines) + "\n"


def _stats_table(stats_dict, title):
    if not stats_dict:
        return ""
    lines = []
    lines.append("### {}".format(title))
    lines.append("")
    lines.append("| channel | count | mean | min | max | std | missing |")
    lines.append("|---------|-------|------|-----|-----|-----|---------|")
    for ch, s in sorted(stats_dict.items()):
        def fmt(v):
            return "{:.4f}".format(v) if v is not None else "N/A"
        lines.append(
            "| {} | {} | {} | {} | {} | {} | {} |".format(
                ch,
                s["count"],
                fmt(s["mean"]),
                fmt(s["min"]),
                fmt(s["max"]),
                fmt(s["std"]),
                s["missing_count"],
            )
        )
    return "\n".join(lines) + "\n"


def write_markdown_report(report_dict, output_dir):
    """Write report.md to output_dir."""
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "report.md")

    lines = []
    lines.append("# CellTelemetryQA Report")
    lines.append("")
    lines.append("**Run ID:** {}".format(report_dict["manifest_run_id"]))
    lines.append("")
    lines.append("**Telemetry file:** {}".format(report_dict["telemetry_file"]))
    lines.append("")
    lines.append("**Total issues:** {}".format(report_dict["total_issues"]))
    lines.append("")
    lines.append("## Issues")
    lines.append("")
    lines.append(_issue_rows(report_dict["issues"]))
    lines.append("")
    lines.append("## Statistics")
    lines.append("")
    lines.append(
        _stats_table(report_dict["candidate_stats"], "Candidate Telemetry Stats")
    )
    if report_dict["baseline_stats"]:
        lines.append("")
        lines.append(
            _stats_table(report_dict["baseline_stats"], "Baseline Telemetry Stats")
        )

    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return path
