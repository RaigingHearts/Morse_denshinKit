"""Contract tests for adaptive receiver PCM signal detection."""

import unittest

from morse_signal import AdaptiveSignalDetector


class AdaptiveSignalDetectorTests(unittest.TestCase):
    def make_detector(self):
        return AdaptiveSignalDetector(
            sample_rate=1000,
            calibration_duration_ms=100,
            noise_floor_alpha=0.1,
            start_multiplier=3.0,
            release_ratio=0.6,
            min_threshold=0.002,
            max_threshold=0.05,
            initial_threshold=0.008,
        )

    def feed(self, detector, rms, count=10):
        return detector.process_rms(rms, count)

    def test_startup_uses_legacy_threshold_until_calibrated(self):
        detector = self.make_detector()
        for _ in range(10):
            self.assertFalse(self.feed(detector, 0.004))
        self.assertTrue(detector.calibrated)
        self.assertAlmostEqual(detector.noise_floor, 0.004)
        self.assertFalse(detector.is_signal)

    def test_startup_legacy_threshold_does_not_drop_normal_signal(self):
        detector = self.make_detector()
        self.assertTrue(self.feed(detector, 0.01))
        self.assertTrue(detector.is_signal)
        self.assertFalse(detector.calibrated)
        self.assertEqual(detector.calibration_position, 0)

        # The first below-release chunk ends the signal and is excluded from
        # calibration; only the following silence chunk advances calibration.
        self.assertFalse(self.feed(detector, 0.004))
        self.assertEqual(detector.calibration_position, 0)
        self.assertFalse(self.feed(detector, 0.004))
        self.assertEqual(detector.calibration_position, 10)

    def test_quiet_environment_can_detect_lower_amplitude_signal_after_calibration(self):
        detector = self.make_detector()
        for _ in range(10):
            self.feed(detector, 0.001)
        self.assertTrue(self.feed(detector, 0.004))
        self.assertTrue(detector.is_signal)

    def test_noise_only_does_not_trigger_after_calibration(self):
        detector = self.make_detector()
        # Startup calibration retains the legacy 0.008 threshold, so this
        # background must remain below it to be classified as silence.
        for _ in range(10):
            self.feed(detector, 0.007)
        for _ in range(30):
            self.assertFalse(self.feed(detector, 0.007))
        self.assertFalse(detector.is_signal)

    def test_noise_floor_tracks_rising_background_during_silence(self):
        detector = self.make_detector()
        for _ in range(10):
            self.feed(detector, 0.002)
        for index in range(1, 101):
            background = 0.002 + (0.013 * index / 100.0)
            self.assertFalse(self.feed(detector, background))
        self.assertGreater(detector.noise_floor, 0.01)
        self.assertFalse(detector.is_signal)

    def test_noise_floor_tracks_falling_background_and_weak_signal(self):
        detector = self.make_detector()
        for _ in range(10):
            self.feed(detector, 0.02)
        for _ in range(200):
            self.feed(detector, 0.001)
        self.assertLess(detector.noise_floor, 0.003)
        self.assertTrue(self.feed(detector, 0.004))

    def test_noise_floor_is_frozen_while_signal_is_present(self):
        detector = self.make_detector()
        for _ in range(10):
            self.feed(detector, 0.002)
        self.feed(detector, 0.02)
        before = detector.noise_floor
        for _ in range(100):
            self.feed(detector, 0.2)
        self.assertEqual(detector.noise_floor, before)

    def test_signal_ending_chunk_does_not_advance_calibration(self):
        detector = self.make_detector()
        for _ in range(3):
            self.feed(detector, 0.002)
        self.assertEqual(detector.calibration_position, 30)
        self.feed(detector, 0.02)
        before = detector.noise_floor
        before_position = detector.calibration_position

        self.assertFalse(self.feed(detector, 0.001))
        self.assertEqual(detector.noise_floor, before)
        self.assertEqual(detector.calibration_position, before_position)

        self.assertFalse(self.feed(detector, 0.001))
        self.assertLess(detector.noise_floor, before)
        self.assertEqual(
            detector.calibration_position, before_position + 10
        )

    def test_hysteresis_prevents_chattering(self):
        detector = self.make_detector()
        for _ in range(10):
            self.feed(detector, 0.01)
        start = detector.start_threshold
        end = detector.end_threshold
        self.assertGreater(start, end)
        self.assertTrue(self.feed(detector, start * 1.01))
        self.assertTrue(self.feed(detector, (start + end) / 2.0))
        self.assertTrue(detector.is_signal)
        self.assertFalse(self.feed(detector, end * 0.99))
        self.assertFalse(detector.is_signal)

    def test_thresholds_are_bounded(self):
        detector = AdaptiveSignalDetector(
            sample_rate=1000,
            calibration_duration_ms=100,
            noise_floor_alpha=0.1,
            start_multiplier=3.0,
            release_ratio=0.6,
            min_threshold=0.002,
            max_threshold=0.01,
            initial_threshold=0.008,
        )
        for _ in range(10):
            self.feed(detector, 0.007)
        self.assertAlmostEqual(detector.start_threshold, 0.01)
        self.assertGreaterEqual(detector.end_threshold, 0.002 * 0.6)

    def test_invalid_configuration_is_rejected(self):
        invalid = (
            {"sample_rate": 0},
            {"calibration_duration_ms": 0},
            {"noise_floor_alpha": 1.5},
            {"start_multiplier": 0.5},
            {"release_ratio": 1.0},
            {"min_threshold": -0.1},
            {"max_threshold": 0.001, "min_threshold": 0.002},
            {"initial_threshold": float("nan")},
        )
        for options in invalid:
            with self.subTest(options=options):
                config = {
                    "sample_rate": 1000,
                    "calibration_duration_ms": 100,
                    "noise_floor_alpha": 0.1,
                    "start_multiplier": 3.0,
                    "release_ratio": 0.6,
                    "min_threshold": 0.002,
                    "max_threshold": 0.05,
                    "initial_threshold": 0.008,
                }
                config.update(options)
                with self.assertRaises((TypeError, ValueError)):
                    AdaptiveSignalDetector(**config)

    def test_non_finite_rms_and_invalid_frame_count_are_rejected(self):
        detector = self.make_detector()
        for rms in (float("nan"), float("inf"), -0.1):
            with self.subTest(rms=rms):
                with self.assertRaises(ValueError):
                    self.feed(detector, rms)
        with self.assertRaises(ValueError):
            self.feed(detector, 0.0, 0)


if __name__ == "__main__":
    unittest.main()
