"""Behavioral tests for the Tkinter playback lifecycle without opening a GUI."""

import importlib.util
import queue
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "morse_sound_generator"


def load_tk_module():
    """Load tk_main with audio dependencies stubbed; no display or audio device is used."""
    numpy_stub = types.ModuleType("numpy")
    sounddevice_stub = types.ModuleType("sounddevice")
    with mock.patch.object(sys, "path", [str(ROOT), str(PACKAGE_DIR)] + sys.path):
        with mock.patch.dict(
            sys.modules,
            {"numpy": numpy_stub, "sounddevice": sounddevice_stub},
        ):
            spec = importlib.util.spec_from_file_location(
                "morse_tk_main_under_test", PACKAGE_DIR / "tk_main.py"
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    return module


class FakeWidget:
    def __init__(self):
        self.config_calls = []
        self.deleted = []

    def config(self, **kwargs):
        self.config_calls.append(kwargs)

    def delete(self, *args):
        self.deleted.append(args)


class FakeMaster:
    def __init__(self):
        self.after_calls = []
        self.destroy_calls = 0

    def after(self, delay, callback):
        self.after_calls.append((delay, callback))

    def destroy(self):
        self.destroy_calls += 1


class FakeThread:
    def __init__(self, alive):
        self.alive = alive

    def is_alive(self):
        return self.alive


class TkinterPlaybackLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_tk_module()

    def make_app(self):
        app = self.module.MorseTelegraphApp.__new__(
            self.module.MorseTelegraphApp
        )
        app.master = FakeMaster()
        app.text_area = FakeWidget()
        app.play_button = FakeWidget()
        app._playback_results = queue.Queue()
        app._playback_thread = FakeThread(False)
        app._closing = False
        app._enable_buttons = mock.Mock()
        return app

    def test_success_reenables_controls_and_clears_text_on_gui_thread(self):
        app = self.make_app()
        app._playback_results.put((True, None))

        app._poll_playback_results()

        self.assertEqual(app.text_area.config_calls, [{"state": self.module.tk.NORMAL}])
        self.assertEqual(app.text_area.deleted, [("1.0", self.module.tk.END)])
        app._enable_buttons.assert_called_once_with()
        self.assertIsNone(app._playback_thread)
        self.assertEqual(len(app.master.after_calls), 1)
        self.assertEqual(app.master.after_calls[0][0], 50)

    def test_failure_reenables_controls_and_preserves_text(self):
        app = self.make_app()
        app._playback_results.put((False, "audio device failed"))

        with mock.patch.object(self.module.messagebox, "showerror") as showerror:
            app._poll_playback_results()

        self.assertEqual(app.text_area.config_calls, [{"state": self.module.tk.NORMAL}])
        self.assertEqual(app.text_area.deleted, [])
        app._enable_buttons.assert_called_once_with()
        showerror.assert_called_once()
        self.assertIn("audio device failed", showerror.call_args[0][1])

    def test_close_during_playback_waits_for_worker_result(self):
        app = self.make_app()
        app._playback_thread = FakeThread(True)

        app._on_close()

        self.assertTrue(app._closing)
        self.assertEqual(app.master.destroy_calls, 0)
        self.assertEqual(len(app.play_button.config_calls), 1)

        app._playback_results.put((True, None))
        app._poll_playback_results()

        self.assertEqual(app.master.destroy_calls, 1)
        self.assertEqual(app.master.after_calls, [])

    def test_close_while_idle_destroys_window_immediately(self):
        app = self.make_app()
        app._playback_thread = None

        app._on_close()

        self.assertTrue(app._closing)
        self.assertEqual(app.master.destroy_calls, 1)


if __name__ == "__main__":
    unittest.main()
