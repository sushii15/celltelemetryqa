# CellTelemetryQA

Offline energy-storage test data quality validator for synthetic voltage, current, temperature, and state-of-charge telemetry CSV logs.

## Features

- Parse telemetry CSV logs with documented units and sampling metadata
- Validate missing/invalid streams against a manifest
- Detect: missing channels, unit mismatches, duplicate record IDs, NaN values, timestamp gaps, short duration, inconsistent run IDs
- Compute descriptive statistics (count, mean, min, max, std) per channel using pure Python
- Generate JSON and Markdown quality reports
- CLI with configurable exit codes for CI integration

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python -m celltelemetryqa.cli \
  --telemetry celltelemetryqa/fixtures/run_b.csv \
  --manifest celltelemetryqa/fixtures/manifest.json \
  --baseline celltelemetryqa/fixtures/run_a.csv \
  --output-dir ctqa_report \
  --fail-on-issue
```

Options:

| Option | Description |
|--------|-------------|
| `--telemetry` | Path to candidate telemetry CSV |
| `--manifest` | Path to manifest JSON |
| `--baseline` | Optional baseline CSV for comparison stats |
| `--output-dir` | Output directory for reports (default: ctqa_report) |
| `--fail-on-issue` | Exit 1 if any issues found |

Exit code 0 = no issues (or --fail-on-issue not set). Exit code 1 = issues found with --fail-on-issue.

## Telemetry CSV Format

```
record_id,timestamp_ms,channel,value,unit,run_id
r001,0,voltage_V,3.650,V,run_a
r002,100,current_A,0.500,A,run_a
r003,200,temperature_C,25.1,C,run_a
r004,300,state_of_charge,0.85,fraction,run_a
```

## Manifest JSON Schema

```json
{
  "run_id": "run_a",
  "sample_interval_ms": 100,
  "expected_channels": ["voltage_V", "current_A", "temperature_C", "state_of_charge"],
  "expected_units": {
    "voltage_V": "V",
    "current_A": "A",
    "temperature_C": "C",
    "state_of_charge": "fraction"
  },
  "expected_duration_ms": 2000
}
```

## Running Tests

```bash
pytest tests/ -v
```

## Project Structure

```
celltelemetryqa/
  celltelemetryqa/
    __init__.py
    parser.py      # parse telemetry CSV
    validator.py   # detect issues
    stats.py       # descriptive statistics per channel
    report.py      # JSON + Markdown report writer
    cli.py         # argparse CLI
    fixtures/
      run_a.csv              # clean baseline (80 records, seed=42)
      run_b.csv              # candidate with injected issues
      manifest.json          # test run metadata
      generate_fixtures.py   # deterministic fixture generator
  tests/
    test_parser.py
    test_validator.py
    test_cli.py
  requirements.txt
  README.md
```

## Disclaimer

No real battery control, chemistry, or safety certifications. For offline data quality validation of synthetic test logs only.
