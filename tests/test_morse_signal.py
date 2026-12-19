"""Tests for hardware-independent PCM signal level detection."""

import math
import unittest

from morse_signal import calculate_rms, is_signal_present


class MorseSignalTests(unittest.TestCase):
    def test_rms_of_constant_samples(self):
        self.assertAlmostEqual(calculate_rms([0.5, -0.5, 0.5, -0.5]), 0.5)

    def test_rms_of_synthetic_sine_wave(self):
        samples = [
            0.2 * math.sin(2.0 * math.pi * index / 32.0)
            for index in range(256)
        ]
        self.assertAlmostEqual(calculate_rms(samples), 0.2 / math.sqrt(2.0), places=5)

    def test_rms_accepts_generators(self):
        self.assertAlmostEqual(
            calculate_rms(value for value in (0.0, 0.3, 0.4)),
            math.sqrt((0.0 + 0.09 + 0.16) / 3.0),
        )

    def test_signal_is_absent_at_or_below_threshold(self):
        self.assertFalse(is_signal_present([0.008, -0.008], 0.008))
        self.assertFalse(is_signal_present([0.004, -0.004], 0.008))

    def test_signal_is_present_above_threshold(self):
        samples = [
            0.02 * math.sin(2.0 * math.pi * index / 16.0)
            for index in range(256)
        ]
        self.assertTrue(is_signal_present(samples, 0.008))

    def test_default_threshold_matches_current_decoder_setting(self):
        self.assertFalse(is_signal_present([0.008] * 16))
        self.assertTrue(is_signal_present([0.009] * 16))

    def test_empty_samples_are_rejected(self):
        with self.assertRaises(ValueError):
            calculate_rms([])

    def test_non_finite_samples_are_rejected(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    calculate_rms([0.0, value])

    def test_non_numeric_samples_are_rejected(self):
        for value in (True, "0.1", None):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    calculate_rms([value])

    def test_invalid_thresholds_are_rejected(self):
        for value in (True, "0.1", None):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    is_signal_present([0.1], value)
        for value in (-0.1, float("nan"), float("inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    is_signal_present([0.1], value)


if __name__ == "__main__":
    unittest.main()
