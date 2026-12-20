"""Tests for shared audio-device enumeration."""

import types
import unittest

from morse_audio_devices import (
    find_device_index,
    format_device_label,
    query_audio_devices,
)


class AudioDeviceEnumerationTests(unittest.TestCase):
    def setUp(self):
        self.sounddevice = types.SimpleNamespace(
            query_devices=lambda: [
                {"name": "Microphone", "max_input_channels": 2, "max_output_channels": 0, "hostapi": 0},
                {"name": "Speakers", "max_input_channels": 0, "max_output_channels": 2, "hostapi": 0},
                {"name": "Loopback", "max_input_channels": 1, "max_output_channels": 2, "hostapi": 1},
                {"name": "Disabled", "max_input_channels": 0, "max_output_channels": 0, "hostapi": 0},
            ],
            default=types.SimpleNamespace(device=(0, 1)),
        )

    def test_input_devices_are_filtered_and_default_is_marked(self):
        devices = query_audio_devices("input", self.sounddevice)
        self.assertEqual([device["index"] for device in devices], [0, 2])
        self.assertTrue(devices[0]["is_default"])
        self.assertFalse(devices[1]["is_default"])

    def test_output_devices_are_filtered_and_default_is_marked(self):
        devices = query_audio_devices("output", self.sounddevice)
        self.assertEqual([device["index"] for device in devices], [1, 2])
        self.assertTrue(devices[0]["is_default"])

    def test_label_retains_index_and_default_marker(self):
        devices = query_audio_devices("output", self.sounddevice)
        self.assertEqual(format_device_label(devices[0]), "[1] Speakers (default)")
        self.assertEqual(find_device_index("[2] Loopback", devices), 2)

    def test_unknown_label_is_rejected(self):
        with self.assertRaises(ValueError):
            find_device_index("[99] Missing", query_audio_devices("input", self.sounddevice))

    def test_invalid_kind_is_rejected(self):
        with self.assertRaises(ValueError):
            query_audio_devices("duplex", self.sounddevice)


if __name__ == "__main__":
    unittest.main()
