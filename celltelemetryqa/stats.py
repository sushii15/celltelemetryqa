"""Compute descriptive statistics per channel using pure Python math."""

import math


class ChannelStats:
    """Descriptive statistics for a single telemetry channel."""

    def __init__(self, channel, count, mean, min_val, max_val, std, missing_count):
        self.channel = channel
        self.count = count
        self.mean = mean
        self.min = min_val
        self.max = max_val
        self.std = std
        self.missing_count = missing_count

    def to_dict(self):
        return {
            "channel": self.channel,
            "count": self.count,
            "mean": self.mean,
            "min": self.min,
            "max": self.max,
            "std": self.std,
            "missing_count": self.missing_count,
        }

    def __repr__(self):
        return (
            "ChannelStats(channel={!r}, count={}, mean={:.4f}, min={:.4f}, "
            "max={:.4f}, std={:.4f}, missing_count={})".format(
                self.channel,
                self.count,
                self.mean if self.mean is not None else 0.0,
                self.min if self.min is not None else 0.0,
                self.max if self.max is not None else 0.0,
                self.std if self.std is not None else 0.0,
                self.missing_count,
            )
        )


def compute_stats(records):
    """
    Compute ChannelStats for each channel in records.

    Parameters
    ----------
    records : list of TelemetryRecord

    Returns
    -------
    dict mapping channel name -> ChannelStats
    """
    by_channel = {}
    for rec in records:
        by_channel.setdefault(rec.channel, []).append(rec)

    result = {}
    for channel, ch_records in by_channel.items():
        total_count = len(ch_records)
        missing_count = sum(
            1 for r in ch_records if isinstance(r.value, float) and math.isnan(r.value)
        )
        valid_values = [
            r.value
            for r in ch_records
            if not (isinstance(r.value, float) and math.isnan(r.value))
        ]

        if valid_values:
            n = len(valid_values)
            mean_val = sum(valid_values) / n
            min_val = min(valid_values)
            max_val = max(valid_values)
            # Population std dev
            variance = sum((v - mean_val) ** 2 for v in valid_values) / n
            std_val = math.sqrt(variance)
        else:
            mean_val = None
            min_val = None
            max_val = None
            std_val = None

        result[channel] = ChannelStats(
            channel=channel,
            count=total_count,
            mean=mean_val,
            min_val=min_val,
            max_val=max_val,
            std=std_val,
            missing_count=missing_count,
        )

    return result
