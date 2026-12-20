"""Shared audio output primitives for the Morse sender applications."""

import math

import numpy as np
import sounddevice as sd

DEFAULT_SAMPLERATE = 44100
DEFAULT_FREQUENCY = 882
DEFAULT_AMPLITUDE = 0.5


def _validate_positive_integer(name, value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("{} must be an integer".format(name))
    if value <= 0:
        raise ValueError("{} must be greater than zero".format(name))


def validate_audio_settings(samplerate, frequency, amplitude=DEFAULT_AMPLITUDE):
    """Validate output settings before opening an audio device."""
    _validate_positive_integer("samplerate", samplerate)
    _validate_positive_integer("frequency", frequency)

    if frequency >= samplerate / 2.0:
        raise ValueError("frequency must be below the Nyquist frequency")

    if isinstance(amplitude, bool) or not isinstance(amplitude, (int, float)):
        raise TypeError("amplitude must be a number")
    if not math.isfinite(amplitude) or not 0.0 <= amplitude <= 1.0:
        raise ValueError("amplitude must be finite and between 0.0 and 1.0")


def _sample_count(duration_ms, samplerate):
    _validate_positive_integer("duration_ms", duration_ms)
    return max(1, int(samplerate * duration_ms / 1000.0))


def generate_sine_wave(
    duration_ms, frequency, samplerate, amplitude=DEFAULT_AMPLITUDE, phase=0.0
):
    """Generate a float32 sine wave beginning at the supplied oscillator phase."""
    validate_audio_settings(samplerate, frequency, amplitude)
    sample_count = _sample_count(duration_ms, samplerate)
    duration_s = duration_ms / 1000.0
    t = np.linspace(0, duration_s, sample_count, endpoint=False)
    wave = amplitude * np.sin(2 * np.pi * frequency * t + phase)
    return wave.astype(np.float32)


def generate_silence(duration_ms, samplerate):
    """Generate a float32 silence buffer."""
    _validate_positive_integer("samplerate", samplerate)
    sample_count = _sample_count(duration_ms, samplerate)
    return np.zeros(sample_count, dtype=np.float32)


class MorsePlayer:
    """Mono Morse tone player with validated settings and continuous phase."""

    def __init__(self, samplerate, frequency, amplitude=DEFAULT_AMPLITUDE, device=None):
        validate_audio_settings(samplerate, frequency, amplitude)
        self.samplerate = samplerate
        self.frequency = frequency
        self.amplitude = amplitude
        self.device = device
        self._phase = 0.0
        self._closed = False
        self.stream = sd.OutputStream(
            samplerate=self.samplerate,
            channels=1,
            dtype="float32",
            device=self.device,
        )
        try:
            self.stream.start()
        except Exception:
            self._closed = True
            try:
                self.stream.close()
            except Exception:
                pass
            raise

    def _ensure_open(self):
        if self._closed:
            raise RuntimeError("audio player is closed")

    def _advance_phase(self, duration_ms):
        sample_count = _sample_count(duration_ms, self.samplerate)
        self._phase = (
            self._phase
            + 2.0 * math.pi * self.frequency * sample_count / self.samplerate
        ) % (2.0 * math.pi)

    def play_sine(self, duration_ms):
        self._ensure_open()
        wave_data = generate_sine_wave(
            duration_ms,
            self.frequency,
            self.samplerate,
            self.amplitude,
            phase=self._phase,
        )
        self.stream.write(wave_data.reshape(-1, 1))
        self._advance_phase(duration_ms)

    def play_silence(self, duration_ms):
        self._ensure_open()
        silence_data = generate_silence(duration_ms, self.samplerate)
        self.stream.write(silence_data.reshape(-1, 1))
        # The oscillator phase continues to advance while the output is silent.
        self._advance_phase(duration_ms)

    def close(self):
        """Stop and close the stream once, attempting close even if stop fails."""
        if self._closed:
            return
        self._closed = True

        stop_error = None
        try:
            self.stream.stop()
        except Exception as error:
            stop_error = error

        try:
            self.stream.close()
        except Exception:
            if stop_error is None:
                raise

        if stop_error is not None:
            raise stop_error
