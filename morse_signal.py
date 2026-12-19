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


class AdaptiveSignalDetector:
    """Track a quiet noise floor and apply bounded hysteretic RMS thresholds.

    During startup calibration the legacy fixed threshold remains active, so
    ordinary-strength Morse audio is not unconditionally discarded. Only
    chunks classified as silence contribute to calibration. The caller must
    start in a sufficiently quiet interval for calibration to complete.
    """

    def __init__(
        self,
        sample_rate,
        calibration_duration_ms=500,
        noise_floor_alpha=0.02,
        start_multiplier=3.0,
        release_ratio=0.6,
        min_threshold=0.002,
        max_threshold=0.05,
        initial_threshold=DEFAULT_RMS_THRESHOLD,
    ):
        if isinstance(sample_rate, bool) or not isinstance(sample_rate, int):
            raise TypeError("sample_rate must be an integer")
        if sample_rate <= 0:
            raise ValueError("sample_rate must be positive")
        if isinstance(calibration_duration_ms, bool) or not isinstance(calibration_duration_ms, int):
            raise TypeError("calibration_duration_ms must be an integer")
        if calibration_duration_ms <= 0:
            raise ValueError("calibration_duration_ms must be positive")

        self.noise_floor_alpha = self._finite_real(
            noise_floor_alpha, "noise_floor_alpha"
        )
        self.start_multiplier = self._finite_real(
            start_multiplier, "start_multiplier"
        )
        self.release_ratio = self._finite_real(release_ratio, "release_ratio")
        self.min_threshold = self._finite_real(min_threshold, "min_threshold")
        self.max_threshold = self._finite_real(max_threshold, "max_threshold")
        self.initial_threshold = self._finite_real(
            initial_threshold, "initial_threshold"
        )

        if not 0.0 < self.noise_floor_alpha <= 1.0:
            raise ValueError("noise_floor_alpha must be in (0, 1]")
        if self.start_multiplier <= 1.0:
            raise ValueError("start_multiplier must be greater than 1")
        if not 0.0 < self.release_ratio < 1.0:
            raise ValueError("release_ratio must be in (0, 1)")
        if self.min_threshold <= 0.0:
            raise ValueError("min_threshold must be positive")
        if self.max_threshold < self.min_threshold:
            raise ValueError("max_threshold must be >= min_threshold")
        if not self.min_threshold <= self.initial_threshold <= self.max_threshold:
            raise ValueError("initial_threshold must be within threshold bounds")

        self.sample_rate = sample_rate
        self.calibration_samples = int(
            round(sample_rate * calibration_duration_ms / 1000.0)
        )
        if self.calibration_samples <= 0:
            raise ValueError("calibration interval must contain at least one sample")
        self.reset()

    @staticmethod
    def _finite_real(value, name):
        if isinstance(value, bool) or not isinstance(value, Real):
            raise TypeError("{} must be a real numeric value".format(name))
        value = float(value)
        if not math.isfinite(value):
            raise ValueError("{} must be finite".format(name))
        return value

    def reset(self):
        """Reset calibration, noise estimate, and signal state."""
        self.calibrated = False
        self.calibration_position = 0
        self.noise_floor = None
        self.is_signal = False
        self.start_threshold = self.initial_threshold
        self.end_threshold = self.initial_threshold * self.release_ratio

    def _update_thresholds(self):
        start = self.noise_floor * self.start_multiplier
        self.start_threshold = min(
            self.max_threshold, max(self.min_threshold, start)
        )
        self.end_threshold = max(
            self.min_threshold * self.release_ratio,
            self.start_threshold * self.release_ratio,
        )

    def _update_noise_floor(self, rms):
        if self.noise_floor is None:
            self.noise_floor = rms
        else:
            self.noise_floor += self.noise_floor_alpha * (
                rms - self.noise_floor
            )
        self._update_thresholds()

    def process_rms(self, rms, frame_count):
        """Consume one chunk RMS and return the current sound/silence state.

        The current chunk is compared against thresholds calculated from
        earlier silence. A chunk that starts or ends a signal never changes
        the noise estimate; adaptation resumes on the following silence chunk.
        """
        rms = self._finite_real(rms, "rms")
        if rms < 0.0:
            raise ValueError("rms must be non-negative")
        if isinstance(frame_count, bool) or not isinstance(frame_count, int):
            raise TypeError("frame_count must be an integer")
        if frame_count <= 0:
            raise ValueError("frame_count must be positive")

        if self.is_signal:
            if rms >= self.end_threshold:
                return True
            self.is_signal = False
            if not self.calibrated:
                self._update_noise_floor(rms)
                self.calibration_position += frame_count
                if self.calibration_position >= self.calibration_samples:
                    self.calibrated = True
            return False

        threshold = self.start_threshold if self.calibrated else self.initial_threshold
        if rms > threshold:
            self.is_signal = True
            return True

        self._update_noise_floor(rms)
        if not self.calibrated:
            self.calibration_position += frame_count
            if self.calibration_position >= self.calibration_samples:
                self.calibrated = True
                self._update_thresholds()
        return False


class PcmSignalTracker:
    """Measure signal/silence durations from PCM frame positions, not wall time.

    A transition is reported at the start of the current chunk. Therefore each
    duration has at most one-chunk boundary uncertainty, but is not affected by
    Python thread scheduling or callback latency. An optional adaptive detector
    can replace the fixed RMS comparison without changing sample-position timing.
    """

    SILENCE = "SILENCE"
    SOUND = "SOUND"

    def __init__(
        self, sample_rate, threshold=DEFAULT_RMS_THRESHOLD, detector=None
    ):
        if isinstance(sample_rate, bool) or not isinstance(sample_rate, int):
            raise TypeError("sample_rate must be an integer")
        if sample_rate <= 0:
            raise ValueError("sample_rate must be positive")
        if isinstance(threshold, bool) or not isinstance(threshold, Real):
            raise TypeError("threshold must be a real numeric value")
        threshold = float(threshold)
        if not math.isfinite(threshold) or threshold < 0:
            raise ValueError("threshold must be finite and non-negative")
        if detector is not None and not isinstance(detector, AdaptiveSignalDetector):
            raise TypeError("detector must be an AdaptiveSignalDetector or None")
        if detector is not None and detector.sample_rate != sample_rate:
            raise ValueError("detector sample_rate must match tracker sample_rate")

        self.sample_rate = sample_rate
        self.threshold = threshold
        self.detector = detector
        self.reset()

    def reset(self):
        """Reset the sample clock and begin in silence."""
        self.state = self.SILENCE
        self.sample_position = 0
        self._state_start_sample = 0
        if self.detector is not None:
            self.detector.reset()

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
        if self.detector is None:
            signal_present = is_signal_present(samples, self.threshold)
        else:
            signal_present = self.detector.process_rms(
                calculate_rms(samples), frame_count
            )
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
        if self.detector is not None:
            self.detector.reset()

    def elapsed_samples(self):
        """Return samples elapsed in the current signal state."""
        return self.sample_position - self._state_start_sample
