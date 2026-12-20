"""Regression tests for appending canned phrases to the sender text area."""

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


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
                "morse_tk_append_text_under_test", PACKAGE_DIR / "tk_main.py"
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    return module


class FakeTextArea:
    def __init__(self, value=""):
        self.value = value
        self.insertions = []
        self.see_calls = []

    def get(self, start, end):
        # Tk Text.get("1.0", tk.END) includes one mandatory final newline.
        return self.value + "\n"

    def insert(self, index, text):
        self.insertions.append((index, text))
        self.value += text

    def see(self, index):
        self.see_calls.append(index)


class AppendTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_tk_module()

    def make_app(self, value=""):
        app = self.module.MorseTelegraphApp.__new__(
            self.module.MorseTelegraphApp
        )
        app.text_area = FakeTextArea(value)
        return app

    def test_phrase_after_manual_text_inserts_one_word_separator(self):
        app = self.make_app("CQ")

        app.append_text("PSE K")

        self.assertEqual(app.text_area.value, "CQ PSE K ")
        self.assertEqual(
            app.text_area.insertions,
            [
                (self.module.tk.END, " "),
                (self.module.tk.END, "PSE K "),
            ],
        )

    def test_phrase_after_existing_space_does_not_duplicate_separator(self):
        app = self.make_app("CQ ")

        app.append_text("PSE K")

        self.assertEqual(app.text_area.value, "CQ PSE K ")
        self.assertEqual(
            app.text_area.insertions,
            [(self.module.tk.END, "PSE K ")],
        )

    def test_phrase_can_be_inserted_into_empty_text(self):
        app = self.make_app()

        app.append_text("PSE K")

        self.assertEqual(app.text_area.value, "PSE K ")
        self.assertEqual(
            app.text_area.insertions,
            [(self.module.tk.END, "PSE K ")],
        )

    def test_phrase_after_line_break_does_not_add_space_before_new_line(self):
        app = self.make_app("CQ\n")

        app.append_text("PSE K")

        self.assertEqual(app.text_area.value, "CQ\nPSE K ")
        self.assertEqual(
            app.text_area.insertions,
            [(self.module.tk.END, "PSE K ")],
        )

    def test_space_button_still_inserts_exactly_one_space(self):
        app = self.make_app("CQ")

        app.append_text(" ")

        self.assertEqual(app.text_area.value, "CQ ")
        self.assertEqual(
            app.text_area.insertions,
            [(self.module.tk.END, " ")],
        )

    def test_phrase_after_tab_does_not_add_an_extra_separator(self):
        app = self.make_app("CQ\t")

        app.append_text("PSE K")

        self.assertEqual(app.text_area.value, "CQ\tPSE K ")
        self.assertEqual(
            app.text_area.insertions,
            [(self.module.tk.END, "PSE K ")],
        )


if __name__ == "__main__":
    unittest.main()
