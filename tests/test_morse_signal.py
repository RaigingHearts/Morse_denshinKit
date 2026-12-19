"""Tests for hardware-independent PCM signal level detection."""

import math
import unittest

import numpy as np

from morse_signal import (
    AdaptiveSignalDetector,
    PcmSignalTracker,
    calculate_rms,
    is_signal_present,
)


class MorseSignalTests(unittest.TestCase):
    def test_rms_of_constant_samples(self):
        self.assertAlmostEqual(calculate_rms([0.5, -0.5, 0.5, -0.5]), 0.5)

    def test_rms_of_synthetic_sine_wave(self):
        samples = [
            0.2 * math.sin(2.0 * math.pi * index / 32.0)
            for index in range(256)
        ]
        self.assertAlmostEqual(calculate_rms(samples), 0.2 / math.sqrt(2.0), places=5)

    def test_rms_uses_vectorized_path_for_numpy_audio_buffers(self):
        samples = np.asarray([0.5, -0.5, 0.5, -0.5], dtype=np.float32).reshape((2, 2))
        self.assertAlmostEqual(calculate_rms(samples), 0.5)

    def test_numpy_audio_buffers_reject_empty_nonfinite_and_nonreal_values(self):
        with self.assertRaises(ValueError):
            calculate_rms(np.asarray([], dtype=np.float32))
        with self.assertRaises(ValueError):
            calculate_rms(np.asarray([0.0, np.nan], dtype=np.float32))
        with self.assertRaises(TypeError):
            calculate_rms(np.asarray([True, False], dtype=np.bool_))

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


class PcmSignalTrackerTests(unittest.TestCase):
    def make_tracker(self):
        return PcmSignalTracker(sample_rate=1000, threshold=0.1)

    def test_transitions_measure_exact_chunk_frame_counts(self):
        tracker = self.make_tracker()
        self.assertIsNone(tracker.process_chunk([0.0] * 10))

        silence_transition = tracker.process_chunk([0.2] * 20)
        self.assertEqual(silence_transition, (PcmSignalTracker.SILENCE, 10))
        self.assertEqual(tracker.state, PcmSignalTracker.SOUND)

        self.assertIsNone(tracker.process_chunk([0.2] * 30))
        sound_transition = tracker.process_chunk([0.0] * 15)
        self.assertEqual(sound_transition, (PcmSignalTracker.SOUND, 50))
        self.assertEqual(tracker.state, PcmSignalTracker.SILENCE)
        self.assertEqual(tracker.elapsed_samples(), 15)

    def test_elapsed_silence_uses_sample_count_not_wall_clock(self):
        tracker = self.make_tracker()
        tracker.process_chunk([0.0] * 100)
        self.assertEqual(tracker.elapsed_samples(), 100)

    def test_overflow_discard_resets_to_silence_after_chunk(self):
        tracker = self.make_tracker()
        tracker.process_chunk([0.2] * 20)
        tracker.discard_chunk([0.2] * 15)

        self.assertEqual(tracker.state, PcmSignalTracker.SILENCE)
        self.assertEqual(tracker.sample_position, 35)
        self.assertEqual(tracker.elapsed_samples(), 0)

    def test_empty_chunk_is_rejected(self):
        tracker = self.make_tracker()
        with self.assertRaises(ValueError):
            tracker.process_chunk([])

    def test_sample_rate_and_threshold_are_validated(self):
        for value in (True, 1000.5, "1000"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    PcmSignalTracker(value)
        for value in (0, -1):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    PcmSignalTracker(value)

    def test_adaptive_detector_drives_tracker_without_changing_sample_timing(self):
        detector = AdaptiveSignalDetector(
            sample_rate=1000,
            calibration_duration_ms=20,
            initial_threshold=0.1,
            min_threshold=0.01,
            max_threshold=0.5,
        )
        tracker = PcmSignalTracker(1000, detector=detector)
        self.assertIsNone(tracker.process_chunk([0.0] * 10))
        self.assertEqual(
            tracker.process_chunk([0.2] * 20),
            (PcmSignalTracker.SILENCE, 10),
        )
        self.assertEqual(
            tracker.process_chunk([0.0] * 10),
            (PcmSignalTracker.SOUND, 20),
        )
        self.assertEqual(tracker.sample_position, 40)
        self.assertEqual(tracker.elapsed_samples(), 10)

    def test_tracker_rejects_detector_with_mismatched_sample_rate(self):
        detector = AdaptiveSignalDetector(sample_rate=2000)
        with self.assertRaises(ValueError):
            PcmSignalTracker(sample_rate=1000, detector=detector)


if __name__ == "__main__":
    unittest.main()
