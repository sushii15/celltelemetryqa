"""Parse telemetry CSV files into records."""

import csv
import math


class TelemetryRecord:
    """Single row from a telemetry CSV."""

    def __init__(self, record_id, timestamp_ms, channel, value, unit, run_id):
        self.record_id = record_id
        self.timestamp_ms = timestamp_ms
        self.channel = channel
        self.value = value
        self.unit = unit
        self.run_id = run_id

    def __repr__(self):
        return (
            "TelemetryRecord(record_id={!r}, timestamp_ms={}, channel={!r}, "
            "value={}, unit={!r}, run_id={!r})".format(
                self.record_id,
                self.timestamp_ms,
                self.channel,
                self.value,
                self.unit,
                self.run_id,
            )
        )


def parse_csv(filepath):
    """
    Parse a telemetry CSV file and return a list of TelemetryRecord objects.

    Expected columns: record_id, timestamp_ms, channel, value, unit, run_id
    Rows with unparseable timestamp_ms are skipped (value will be NaN for bad values).
    """
    records = []
    with open(filepath, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            record_id = row.get("record_id", "").strip()
            channel = row.get("channel", "").strip()
            unit = row.get("unit", "").strip()
            run_id = row.get("run_id", "").strip()

            # Parse timestamp
            try:
                timestamp_ms = int(row.get("timestamp_ms", "").strip())
            except (ValueError, AttributeError):
                timestamp_ms = -1

            # Parse value - keep as float, NaN for invalid
            raw_value = row.get("value", "").strip()
            try:
                value = float(raw_value)
            except (ValueError, AttributeError):
                value = math.nan

            records.append(
                TelemetryRecord(
                    record_id=record_id,
                    timestamp_ms=timestamp_ms,
                    channel=channel,
                    value=value,
                    unit=unit,
                    run_id=run_id,
                )
            )
    return records
