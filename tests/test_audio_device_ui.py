"""Structural tests for selectable input and output device wiring."""

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read_tree(relative_path):
    source = (ROOT / relative_path).read_text(encoding="utf-8")
    return ast.parse(source, filename=relative_path), source


class AudioDeviceUiTests(unittest.TestCase):
    def test_sender_gui_exposes_refreshable_output_selection(self):
        tree, source = read_tree("morse_sound_generator/tk_main.py")
        self.assertIn("refresh_output_devices", source)
        self.assertIn("output_device_combobox", source)
        self.assertIn('device=self.output_device_index', source)
        self.assertIn("query_audio_devices(\"output\")", source)

    def test_decoder_gui_exposes_refreshable_input_selection(self):
        tree, source = read_tree("morse_decoader/main.py")
        self.assertIn("refresh_input_devices", source)
        self.assertIn("input_device_combobox", source)
        self.assertIn("device=selected_device", source)
        self.assertIn("device=device", source)
        self.assertNotIn("INPUT_DEVICE_INDEX", source)
        self.assertNotIn("sd.default.device", source)

    def test_sender_cli_supports_device_listing_and_selection(self):
        tree, source = read_tree("morse_sound_generator/main.py")
        self.assertIn("getopt.getopt(sys.argv[1:], 'f:d:l')", source)
        self.assertIn('option == "-l"', source)
        self.assertIn('option == "-d"', source)
        self.assertIn("device=selected_device", source)


if __name__ == "__main__":
    unittest.main()
