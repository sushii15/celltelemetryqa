"""Tests for celltelemetryqa.parser."""

import csv
import math
import os
import tempfile

import pytest

from celltelemetryqa.parser import parse_csv, TelemetryRecord


FIXTURE_DIR = os.path.join(
    os.path.dirname(__file__), "..", "celltelemetryqa", "fixtures"
)


def _write_csv(path, rows, fieldnames=None):
    if fieldnames is None:
        fieldnames = ["record_id", "timestamp_ms", "channel", "value", "unit", "run_id"]
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def test_parse_csv_returns_list():
    """parse_csv on run_a fixture returns a non-empty list of TelemetryRecords."""
    path = os.path.join(FIXTURE_DIR, "run_a.csv")
    records = parse_csv(path)
    assert isinstance(records, list)
    assert len(records) > 0
    assert isinstance(records[0], TelemetryRecord)


def test_parse_csv_field_types():
    """Fields are correctly typed after parsing."""
    path = os.path.join(FIXTURE_DIR, "run_a.csv")
    records = parse_csv(path)
    r = records[0]
    assert isinstance(r.record_id, str)
    assert isinstance(r.timestamp_ms, int)
    assert isinstance(r.channel, str)
    assert isinstance(r.value, float)
    assert isinstance(r.unit, str)
    assert isinstance(r.run_id, str)


def test_parse_csv_80_records():
    """run_a.csv should contain exactly 80 records."""
    path = os.path.join(FIXTURE_DIR, "run_a.csv")
    records = parse_csv(path)
    assert len(records) == 80


def test_parse_empty():
    """parse_csv on a file with only a header returns an empty list."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8", newline=""
    ) as fh:
        fh.write("record_id,timestamp_ms,channel,value,unit,run_id\n")
        tmp = fh.name
    try:
        records = parse_csv(tmp)
        assert records == []
    finally:
        os.unlink(tmp)


def test_parse_nan_value():
    """A row with value='NaN' is parsed as math.nan float."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8", newline=""
    ) as fh:
        fh.write("record_id,timestamp_ms,channel,value,unit,run_id\n")
        fh.write("r001,0,temperature_C,NaN,C,run_a\n")
        tmp = fh.name
    try:
        records = parse_csv(tmp)
        assert len(records) == 1
        assert math.isnan(records[0].value)
    finally:
        os.unlink(tmp)


def test_multichannel():
    """Multiple channels in one file are all parsed correctly."""
    rows = [
        {"record_id": "r001", "timestamp_ms": 0, "channel": "voltage_V",
         "value": 3.65, "unit": "V", "run_id": "run_a"},
        {"record_id": "r002", "timestamp_ms": 0, "channel": "current_A",
         "value": 0.5, "unit": "A", "run_id": "run_a"},
        {"record_id": "r003", "timestamp_ms": 0, "channel": "temperature_C",
         "value": 25.0, "unit": "C", "run_id": "run_a"},
    ]
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8", newline=""
    ) as fh:
        tmp = fh.name
    try:
        _write_csv(tmp, rows)
        records = parse_csv(tmp)
        assert len(records) == 3
        channels = {r.channel for r in records}
        assert channels == {"voltage_V", "current_A", "temperature_C"}
    finally:
        os.unlink(tmp)
