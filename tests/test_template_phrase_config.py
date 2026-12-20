"""Tests for configurable sender template phrase buttons."""

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

from morse_sound_generator import appconfig


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "morse_sound_generator"


def load_tk_module():
    numpy_stub = types.ModuleType("numpy")
    sounddevice_stub = types.ModuleType("sounddevice")
    with mock.patch.object(sys, "path", [str(ROOT), str(PACKAGE_DIR)] + sys.path):
        with mock.patch.dict(
            sys.modules,
            {"numpy": numpy_stub, "sounddevice": sounddevice_stub},
        ):
            spec = importlib.util.spec_from_file_location(
                "morse_tk_template_phrase_under_test", PACKAGE_DIR / "tk_main.py"
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    return module


class FakeEntry:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class TemplatePhraseConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_tk_module()

    def make_app(self):
        app = self.module.MorseTelegraphApp.__new__(
            self.module.MorseTelegraphApp
        )
        app.my_callsign_entry = FakeEntry(" JA1ABC ")
        app.their_callsign_entry = FakeEntry(" JA2XYZ ")
        app.my_state_entry = FakeEntry(" NIIGATA ")
        app.my_city_entry = FakeEntry(" SADO ")
        return app

    def test_four_existing_buttons_keep_labels_templates_and_grid_positions(self):
        self.assertEqual(
            [
                (item["label"], item["template"], item["row"], item["column"])
                for item in appconfig.TEMPLATE_PHRASE_BUTTONS
            ],
            [
                (
                    "全局呼び出し\\n（自局サイン付き）",
                    "CQ CQ CQ DE {my_callsign} {my_callsign} {my_callsign}",
                    0, 0,
                ),
                (
                    "相手局への呼び出し応答\\n（自局サイン付き）",
                    "{their_callsign} DE {my_callsign}",
                    0, 1,
                ),
                (
                    "おはようございますOMさん\\nコールありがとうございます。BT",
                    "GM DR OM TNK FER UR CALL BT",
                    0, 2,
                ),
                (
                    "RSTは最良\\n私の発信場所△△ 名前は▽▽",
                    "UR RST 599 ES QTH {my_state} {my_city}",
                    0, 3,
                ),
            ],
        )

    def test_dynamic_callsigns_are_resolved_at_invocation_time(self):
        app = self.make_app()
        result = app._resolve_template_phrase(
            "CQ CQ CQ DE {my_callsign} {my_callsign} {my_callsign}"
        )
        self.assertEqual(result, "CQ CQ CQ DE JA1ABC JA1ABC JA1ABC")

    def test_other_station_callsign_is_resolved(self):
        app = self.make_app()
        result = app._resolve_template_phrase(
            "{their_callsign} DE {my_callsign}"
        )
        self.assertEqual(result, "JA2XYZ DE JA1ABC")

    def test_qth_values_are_resolved(self):
        app = self.make_app()
        result = app._resolve_template_phrase(
            "UR RST 599 ES QTH {my_state} {my_city}"
        )
        self.assertEqual(result, "UR RST 599 ES QTH NIIGATA SADO")

    def test_static_template_is_preserved(self):
        app = self.make_app()
        result = app._resolve_template_phrase("GM DR OM TNK FER UR CALL BT")
        self.assertEqual(result, "GM DR OM TNK FER UR CALL BT")


if __name__ == "__main__":
    unittest.main()
