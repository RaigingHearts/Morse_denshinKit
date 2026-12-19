"""Hardware-independent PCM level measurement for the Morse decoder."""

import math
from numbers import Real


DEFAULT_RMS_THRESHOLD = 0.008


def calculate_rms(samples):
    """Return RMS amplitude for a one-dimensional iterable of PCM samples."""
    if hasattr(samples, "flat"):
        samples = samples.flat

    try:
        iterator = iter(samples)
    except TypeError:
        raise TypeError("samples must be an iterable of numeric values")

    total_squared = 0.0
    count = 0
    for sample in iterator:
        if isinstance(sample, bool) or not isinstance(sample, Real):
            raise TypeError("PCM samples must be real numeric values")
        value = float(sample)
        if not math.isfinite(value):
            raise ValueError("PCM samples must be finite")
        total_squared += value * value
        count += 1

    if count == 0:
        raise ValueError("samples must not be empty")
    return math.sqrt(total_squared / count)


def is_signal_present(samples, threshold=DEFAULT_RMS_THRESHOLD):
    """Return True when the chunk RMS is strictly above threshold."""
    if isinstance(threshold, bool) or not isinstance(threshold, Real):
        raise TypeError("threshold must be a real numeric value")
    threshold = float(threshold)
    if not math.isfinite(threshold) or threshold < 0:
        raise ValueError("threshold must be finite and non-negative")
    return calculate_rms(samples) > threshold
