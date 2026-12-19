"""Hardware-independent PCM level measurement for the Morse decoder."""

import math
from numbers import Real


DEFAULT_RMS_THRESHOLD = 0.008


def calculate_rms(samples):
    """Return RMS amplitude for a one-dimensional iterable of PCM samples.

    NumPy audio buffers use a vectorized float64 path to minimize per-sample
    Python overhead in the real-time input loop. Other iterables retain the
    dependency-free validation path.
    """
    if all(hasattr(samples, name) for name in ("dtype", "size", "astype", "mean")):
        dtype_kind = getattr(samples.dtype, "kind", None)
        if dtype_kind not in ("i", "u", "f"):
            raise TypeError("PCM samples must be real numeric values")
        sample_count = int(samples.size)
        if sample_count == 0:
            raise ValueError("samples must not be empty")
        values = samples.astype("float64", copy=False)
        mean_square = float((values * values).mean())
        if not math.isfinite(mean_square):
            raise ValueError("PCM samples must be finite")
        return math.sqrt(mean_square)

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


class PcmSignalTracker:
    """Measure signal/silence durations from PCM frame positions, not wall time.

    A transition is reported at the start of the current chunk. Therefore each
    duration has at most one-chunk boundary uncertainty, but is not affected by
    Python thread scheduling or callback latency.
    """

    SILENCE = "SILENCE"
    SOUND = "SOUND"

    def __init__(self, sample_rate, threshold=DEFAULT_RMS_THRESHOLD):
        if isinstance(sample_rate, bool) or not isinstance(sample_rate, int):
            raise TypeError("sample_rate must be an integer")
        if sample_rate <= 0:
            raise ValueError("sample_rate must be positive")
        if isinstance(threshold, bool) or not isinstance(threshold, Real):
            raise TypeError("threshold must be a real numeric value")
        threshold = float(threshold)
        if not math.isfinite(threshold) or threshold < 0:
            raise ValueError("threshold must be finite and non-negative")

        self.sample_rate = sample_rate
        self.threshold = threshold
        self.reset()

    def reset(self):
        """Reset the sample clock and begin in silence."""
        self.state = self.SILENCE
        self.sample_position = 0
        self._state_start_sample = 0

    @staticmethod
    def _frame_count(samples):
        try:
            frame_count = len(samples)
        except TypeError:
            raise TypeError("PCM chunks must have a frame count")
        if frame_count <= 0:
            raise ValueError("PCM chunks must not be empty")
        return frame_count

    def process_chunk(self, samples):
        """Consume one chunk and return (previous_state, duration_samples).

        Returns None when the signal state did not change.
        """
        frame_count = self._frame_count(samples)
        signal_present = is_signal_present(samples, self.threshold)
        chunk_start = self.sample_position
        self.sample_position += frame_count

        if signal_present and self.state == self.SILENCE:
            duration = chunk_start - self._state_start_sample
            self.state = self.SOUND
            self._state_start_sample = chunk_start
            return self.SILENCE, duration

        if not signal_present and self.state == self.SOUND:
            duration = chunk_start - self._state_start_sample
            self.state = self.SILENCE
            self._state_start_sample = chunk_start
            return self.SOUND, duration

        return None

    def discard_chunk(self, samples):
        """Advance past an overflowed chunk and resynchronize in silence."""
        self.sample_position += self._frame_count(samples)
        self.state = self.SILENCE
        self._state_start_sample = self.sample_position

    def elapsed_samples(self):
        """Return samples elapsed in the current signal state."""
        return self.sample_position - self._state_start_sample
