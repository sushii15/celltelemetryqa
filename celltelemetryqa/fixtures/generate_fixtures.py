"""
Generate synthetic telemetry fixtures with seed=42.

run_a.csv : 4 channels x 20 samples at 100ms intervals = 80 records, all clean.
run_b.csv : same structure with injected issues:
  - 1 duplicate record_id
  - 1 unit_mismatch (voltage_V appears with unit "mV" for one record)
  - 1 gap (300ms instead of 100ms between two voltage readings)
  - 1 NaN value in temperature_C
  - missing channel: state_of_charge never appears
manifest.json : run_id="run_a", sample_interval_ms=100, expected_duration_ms=2000
"""

import csv
import json
import os
import random

SEED = 42
CHANNELS = ["voltage_V", "current_A", "temperature_C", "state_of_charge"]
UNITS = {
    "voltage_V": "V",
    "current_A": "A",
    "temperature_C": "C",
    "state_of_charge": "fraction",
}
N_SAMPLES = 20
INTERVAL_MS = 100
RUN_A_ID = "run_a"
RUN_B_ID = "run_a"  # run_b records still belong to run_a; manifest run_id = run_a

# Value ranges (realistic but synthetic)
VALUE_BASE = {
    "voltage_V": 3.65,
    "current_A": 0.50,
    "temperature_C": 25.0,
    "state_of_charge": 0.85,
}
VALUE_NOISE = {
    "voltage_V": 0.005,
    "current_A": 0.010,
    "temperature_C": 0.200,
    "state_of_charge": 0.005,
}


def make_records_clean(run_id, start_record_num=1):
    """Return list of dicts for a clean run."""
    rng = random.Random(SEED)
    records = []
    rec_num = start_record_num
    for sample_i in range(N_SAMPLES):
        ts = sample_i * INTERVAL_MS
        for ch in CHANNELS:
            noise = rng.gauss(0, VALUE_NOISE[ch])
            value = VALUE_BASE[ch] + noise
            rec_id = "r{:04d}".format(rec_num)
            records.append(
                {
                    "record_id": rec_id,
                    "timestamp_ms": ts,
                    "channel": ch,
                    "value": round(value, 6),
                    "unit": UNITS[ch],
                    "run_id": run_id,
                }
            )
            rec_num += 1
    return records, rec_num


def make_records_with_issues():
    """
    Return list of dicts for run_b with injected issues.
    Issues injected:
      1. duplicate_record: r0005 appears twice
      2. unit_mismatch: one voltage_V record has unit "mV"
      3. gap: timestamp jump of 300ms (instead of 100ms) between two voltage readings
      4. nan_value: one temperature_C value is "NaN"
      5. missing_channel: state_of_charge channel is entirely absent
    """
    rng = random.Random(SEED)
    records = []
    rec_num = 1
    gap_applied = False
    nan_applied = False
    unit_mismatch_applied = False
    duplicate_applied = False

    # We use 3 channels (drop state_of_charge entirely)
    channels_b = ["voltage_V", "current_A", "temperature_C"]
    # Build a voltage-only timestamp tracker for gap injection
    voltage_ts_prev = None

    for sample_i in range(N_SAMPLES):
        ts = sample_i * INTERVAL_MS

        for ch in channels_b:
            noise = rng.gauss(0, VALUE_NOISE[ch])
            value = VALUE_BASE[ch] + noise
            rec_id = "r{:04d}".format(rec_num)

            # Inject gap: shift timestamp_ms forward for voltage at sample index 10
            actual_ts = ts
            if ch == "voltage_V" and sample_i == 10 and not gap_applied:
                actual_ts = ts + 200  # adds extra 200ms, making delta = 300ms
                gap_applied = True

            # Inject NaN for temperature_C at sample index 5
            if ch == "temperature_C" and sample_i == 5 and not nan_applied:
                value = float("nan")
                nan_applied = True

            # Inject unit_mismatch for voltage_V at sample index 3
            unit = UNITS[ch]
            if ch == "voltage_V" and sample_i == 3 and not unit_mismatch_applied:
                unit = "mV"
                unit_mismatch_applied = True

            row = {
                "record_id": rec_id,
                "timestamp_ms": actual_ts,
                "channel": ch,
                "value": round(value, 6) if value == value else "NaN",
                "unit": unit,
                "run_id": RUN_B_ID,
            }
            records.append(row)
            rec_num += 1

            # Inject duplicate: repeat r0005 after r0005's real position
            if rec_id == "r0005" and not duplicate_applied:
                dup_row = dict(row)
                # same record_id but different data to show it's a true duplicate id
                records.append(dup_row)
                duplicate_applied = True

    return records


def write_csv(filepath, records):
    fieldnames = ["record_id", "timestamp_ms", "channel", "value", "unit", "run_id"]
    with open(filepath, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in records:
            writer.writerow(row)


def main():
    here = os.path.dirname(os.path.abspath(__file__))

    # --- run_a.csv (clean) ---
    records_a, _ = make_records_clean(RUN_A_ID, start_record_num=1)
    write_csv(os.path.join(here, "run_a.csv"), records_a)
    print("Written run_a.csv ({} records)".format(len(records_a)))

    # --- run_b.csv (with issues) ---
    records_b = make_records_with_issues()
    write_csv(os.path.join(here, "run_b.csv"), records_b)
    print("Written run_b.csv ({} records)".format(len(records_b)))

    # --- manifest.json ---
    manifest = {
        "run_id": "run_a",
        "sample_interval_ms": INTERVAL_MS,
        "expected_channels": CHANNELS,
        "expected_units": UNITS,
        "expected_duration_ms": (N_SAMPLES - 1) * INTERVAL_MS,
    }
    manifest_path = os.path.join(here, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print("Written manifest.json")


if __name__ == "__main__":
    main()
