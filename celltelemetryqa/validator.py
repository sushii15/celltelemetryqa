"""Validate telemetry records against a manifest."""

import math


class TelemetryIssue:
    """Evidence of a data quality problem in a telemetry stream."""

    def __init__(self, record_id, timestamp_ms, channel, issue_type, description):
        self.record_id = record_id
        self.timestamp_ms = timestamp_ms
        self.channel = channel
        self.issue_type = issue_type
        self.description = description

    def to_dict(self):
        return {
            "record_id": self.record_id,
            "timestamp_ms": self.timestamp_ms,
            "channel": self.channel,
            "issue_type": self.issue_type,
            "description": self.description,
        }

    def __repr__(self):
        return (
            "TelemetryIssue(record_id={!r}, issue_type={!r}, description={!r})".format(
                self.record_id, self.issue_type, self.description
            )
        )


def validate_telemetry(records, manifest):
    """
    Validate telemetry records against manifest metadata.

    Parameters
    ----------
    records : list of TelemetryRecord
    manifest : dict (parsed manifest.json)

    Returns
    -------
    list of TelemetryIssue
    """
    issues = []

    run_id = manifest.get("run_id", "")
    expected_interval = manifest.get("sample_interval_ms", 100)
    expected_channels = manifest.get("expected_channels", [])
    expected_units = manifest.get("expected_units", {})
    expected_duration_ms = manifest.get("expected_duration_ms", 0)
    gap_threshold = expected_interval * 2

    # --- inconsistent_run_id ---
    for rec in records:
        if rec.run_id != run_id:
            issues.append(
                TelemetryIssue(
                    record_id=rec.record_id,
                    timestamp_ms=rec.timestamp_ms,
                    channel=rec.channel,
                    issue_type="inconsistent_run_id",
                    description=(
                        "Record run_id {!r} does not match manifest run_id {!r}".format(
                            rec.run_id, run_id
                        )
                    ),
                )
            )

    # --- nan_value ---
    for rec in records:
        if isinstance(rec.value, float) and math.isnan(rec.value):
            issues.append(
                TelemetryIssue(
                    record_id=rec.record_id,
                    timestamp_ms=rec.timestamp_ms,
                    channel=rec.channel,
                    issue_type="nan_value",
                    description="Value is NaN or non-numeric for channel {!r}".format(
                        rec.channel
                    ),
                )
            )

    # --- unit_mismatch ---
    for rec in records:
        expected_unit = expected_units.get(rec.channel)
        if expected_unit is not None and rec.unit != expected_unit:
            issues.append(
                TelemetryIssue(
                    record_id=rec.record_id,
                    timestamp_ms=rec.timestamp_ms,
                    channel=rec.channel,
                    issue_type="unit_mismatch",
                    description=(
                        "Channel {!r} has unit {!r} but manifest expects {!r}".format(
                            rec.channel, rec.unit, expected_unit
                        )
                    ),
                )
            )

    # --- duplicate_record ---
    seen_ids = {}
    for rec in records:
        if rec.record_id in seen_ids:
            issues.append(
                TelemetryIssue(
                    record_id=rec.record_id,
                    timestamp_ms=rec.timestamp_ms,
                    channel=rec.channel,
                    issue_type="duplicate_record",
                    description="record_id {!r} appears more than once".format(
                        rec.record_id
                    ),
                )
            )
        else:
            seen_ids[rec.record_id] = rec

    # Group records by channel for gap and duration checks
    by_channel = {}
    for rec in records:
        by_channel.setdefault(rec.channel, []).append(rec)

    # Sort each channel by timestamp
    for ch in by_channel:
        by_channel[ch].sort(key=lambda r: r.timestamp_ms)

    # --- missing_channel ---
    for ch in expected_channels:
        if ch not in by_channel:
            issues.append(
                TelemetryIssue(
                    record_id="N/A",
                    timestamp_ms=-1,
                    channel=ch,
                    issue_type="missing_channel",
                    description="Expected channel {!r} never appears in records".format(ch),
                )
            )

    # --- gap and short_duration ---
    for ch, ch_records in by_channel.items():
        # gap detection
        for i in range(1, len(ch_records)):
            delta = ch_records[i].timestamp_ms - ch_records[i - 1].timestamp_ms
            if delta >= gap_threshold:
                issues.append(
                    TelemetryIssue(
                        record_id=ch_records[i].record_id,
                        timestamp_ms=ch_records[i].timestamp_ms,
                        channel=ch,
                        issue_type="gap",
                        description=(
                            "Gap of {}ms between timestamps {}ms and {}ms for channel "
                            "{!r} (threshold {}ms)".format(
                                delta,
                                ch_records[i - 1].timestamp_ms,
                                ch_records[i].timestamp_ms,
                                ch,
                                gap_threshold,
                            )
                        ),
                    )
                )

        # short_duration detection
        if len(ch_records) >= 2:
            duration = ch_records[-1].timestamp_ms - ch_records[0].timestamp_ms
            if duration < expected_duration_ms * 0.9:
                issues.append(
                    TelemetryIssue(
                        record_id=ch_records[0].record_id,
                        timestamp_ms=ch_records[0].timestamp_ms,
                        channel=ch,
                        issue_type="short_duration",
                        description=(
                            "Channel {!r} duration {}ms is less than 90% of expected "
                            "{}ms".format(ch, duration, expected_duration_ms)
                        ),
                    )
                )

    return issues
