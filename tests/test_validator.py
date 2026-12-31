"""Tests for celltelemetryqa.validator."""

import math
import os

import pytest

from celltelemetryqa.parser import TelemetryRecord
from celltelemetryqa.validator import validate_telemetry, TelemetryIssue

FIXTURE_DIR = os.path.join(
    os.path.dirname(__file__), "..", "celltelemetryqa", "fixtures"
)

MANIFEST = {
    "run_id": "run_a",
    "sample_interval_ms": 100,
    "expected_channels": ["voltage_V", "current_A", "temperature_C", "state_of_charge"],
    "expected_units": {
        "voltage_V": "V",
        "current_A": "A",
        "temperature_C": "C",
        "state_of_charge": "fraction",
    },
    "expected_duration_ms": 1900,
}


def _make_clean_records(n=20, run_id="run_a"):
    """Return n clean records per channel (4 channels)."""
    records = []
    channels = ["voltage_V", "current_A", "temperature_C", "state_of_charge"]
    bases = {"voltage_V": 3.65, "current_A": 0.5,
              "temperature_C": 25.0, "state_of_charge": 0.85}
    units = {"voltage_V": "V", "current_A": "A",
              "temperature_C": "C", "state_of_charge": "fraction"}
    rec_num = 1
    for i in range(n):
        ts = i * 100
        for ch in channels:
            records.append(
                TelemetryRecord(
                    record_id="r{:04d}".format(rec_num),
                    timestamp_ms=ts,
                    channel=ch,
                    value=bases[ch],
                    unit=units[ch],
                    run_id=run_id,
                )
            )
            rec_num += 1
    return records


def test_clean_no_issues():
    """Clean records produce zero issues."""
    records = _make_clean_records()
    issues = validate_telemetry(records, MANIFEST)
    issue_types = [i.issue_type for i in issues]
    # Only allow short_duration if duration is genuinely short; for 20 samples it is fine
    assert len(issues) == 0, "Expected no issues but got: {}".format(issue_types)


def test_duplicate_record_id():
    """A repeated record_id triggers duplicate_record issue."""
    records = _make_clean_records()
    # Duplicate the first record (same id)
    dup = TelemetryRecord(
        record_id=records[0].record_id,
        timestamp_ms=records[0].timestamp_ms,
        channel=records[0].channel,
        value=records[0].value,
        unit=records[0].unit,
        run_id=records[0].run_id,
    )
    records.append(dup)
    issues = validate_telemetry(records, MANIFEST)
    types = [i.issue_type for i in issues]
    assert "duplicate_record" in types


def test_unit_mismatch():
    """A record with wrong unit triggers unit_mismatch."""
    records = _make_clean_records()
    # Change unit of first voltage record to mV
    for r in records:
        if r.channel == "voltage_V":
            r.unit = "mV"
            break
    issues = validate_telemetry(records, MANIFEST)
    types = [i.issue_type for i in issues]
    assert "unit_mismatch" in types


def test_gap_detected():
    """A gap > 2x interval triggers gap issue."""
    records = _make_clean_records()
    # Inject a 300ms gap in voltage_V at index 10
    voltage_records = [r for r in records if r.channel == "voltage_V"]
    voltage_records[10].timestamp_ms = voltage_records[9].timestamp_ms + 300
    issues = validate_telemetry(records, MANIFEST)
    types = [i.issue_type for i in issues]
    assert "gap" in types


def test_nan_value():
    """A NaN value triggers nan_value issue."""
    records = _make_clean_records()
    for r in records:
        if r.channel == "temperature_C":
            r.value = math.nan
            break
    issues = validate_telemetry(records, MANIFEST)
    types = [i.issue_type for i in issues]
    assert "nan_value" in types


def test_missing_channel():
    """Absent channel triggers missing_channel issue."""
    records = [r for r in _make_clean_records() if r.channel != "state_of_charge"]
    issues = validate_telemetry(records, MANIFEST)
    types = [i.issue_type for i in issues]
    assert "missing_channel" in types
    missing_issues = [i for i in issues if i.issue_type == "missing_channel"]
    assert any(i.channel == "state_of_charge" for i in missing_issues)


def test_inconsistent_run_id():
    """A record with wrong run_id triggers inconsistent_run_id issue."""
    records = _make_clean_records()
    records[0].run_id = "wrong_run"
    issues = validate_telemetry(records, MANIFEST)
    types = [i.issue_type for i in issues]
    assert "inconsistent_run_id" in types


def test_short_duration():
    """Only 2 samples per channel triggers short_duration."""
    # 2 samples at ts=0 and ts=100 => duration=100ms < 1900*0.9=1710ms
    records = _make_clean_records(n=2)
    issues = validate_telemetry(records, MANIFEST)
    types = [i.issue_type for i in issues]
    assert "short_duration" in types


def test_run_b_has_expected_issues():
    """run_b fixture triggers at least duplicate, unit_mismatch, gap, nan, missing_channel."""
    from celltelemetryqa.parser import parse_csv
    path = os.path.join(FIXTURE_DIR, "run_b.csv")
    records = parse_csv(path)
    issues = validate_telemetry(records, MANIFEST)
    types = {i.issue_type for i in issues}
    assert "duplicate_record" in types
    assert "unit_mismatch" in types
    assert "gap" in types
    assert "nan_value" in types
    assert "missing_channel" in types
