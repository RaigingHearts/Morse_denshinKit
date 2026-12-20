"""GUI behavior tests for refreshing audio-device lists."""

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "morse_sound_generator"


def _load_module(name, path, extra_modules=None):
    stubs = {
        "numpy": types.ModuleType("numpy"),
        "sounddevice": types.ModuleType("sounddevice"),
    }
    stubs["sounddevice"].PortAudioError = type("PortAudioError", (Exception,), {})
    stubs["sounddevice"].InputStream = object
    if extra_modules:
        stubs.update(extra_modules)
    with mock.patch.object(sys, "path", [str(ROOT), str(PACKAGE_DIR)] + sys.path):
        with mock.patch.dict(sys.modules, stubs):
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    return module


def load_sender():
    return _load_module(
        "morse_sender_devices_under_test", PACKAGE_DIR / "tk_main.py"
    )


def load_receiver():
    return _load_module(
        "morse_receiver_devices_under_test", ROOT / "morse_decoader" / "main.py"
    )


class FakeVariable:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class FakeWidget:
    def __init__(self):
        self.values = None
        self.config_calls = []

    def __setitem__(self, key, value):
        if key == "values":
            self.values = value

    def config(self, **kwargs):
        self.config_calls.append(kwargs)


DEVICES = [
    {"index": 4, "name": "Realtek Speakers", "is_default": False},
    {"index": 7, "name": "USB Output", "is_default": True},
]


class AudioDeviceRefreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sender = load_sender()
        cls.receiver = load_receiver()

    def make_sender(self, selected="[4] Realtek Speakers"):
        app = self.sender.MorseTelegraphApp.__new__(self.sender.MorseTelegraphApp)
        app.output_device_variable = FakeVariable(selected)
        app.output_device_combobox = FakeWidget()
        app.output_device_status_label = FakeWidget()
        app.output_devices = list(DEVICES)
        app.output_device_by_label = {
            "システム既定": None,
            "[4] Realtek Speakers": 4,
            "[7] USB Output (default)": 7,
        }
        app.output_device_index = 4
        return app

    def make_receiver(self, selected="[4] Realtek Microphone"):
        app = self.receiver.MorseDecoderApp.__new__(self.receiver.MorseDecoderApp)
        app.input_device_variable = FakeVariable(selected)
        app.input_device_combobox = FakeWidget()
        app.input_devices = list(DEVICES)
        app.input_device_by_label = {
            "システム既定": None,
            "[4] Realtek Microphone": 4,
            "[7] USB Input (default)": 7,
        }
        app.input_device_index = 4
        return app

    def test_sender_refresh_preserves_existing_device_selection(self):
        app = self.make_sender()
        with mock.patch.object(self.sender, "query_audio_devices", return_value=DEVICES):
            app.refresh_output_devices()

        self.assertEqual(app.output_device_variable.get(), "[4] Realtek Speakers")
        self.assertEqual(app.output_device_index, 4)
        self.assertEqual(app.output_device_combobox.values[0], "システム既定")
        self.assertEqual(app.output_device_status_label.config_calls[-1], {"text": "2台"})

    def test_sender_refresh_falls_back_to_new_default_when_selection_disappears(self):
        app = self.make_sender()
        remaining = [DEVICES[1]]
        with mock.patch.object(self.sender, "query_audio_devices", return_value=remaining):
            app.refresh_output_devices()

        self.assertEqual(app.output_device_variable.get(), "[7] USB Output (default)")
        self.assertEqual(app.output_device_index, 7)

    def test_sender_refresh_failure_resets_to_system_default_and_reports_error(self):
        app = self.make_sender()
        with mock.patch.object(
            self.sender, "query_audio_devices", side_effect=RuntimeError("PortAudio unavailable")
        ):
            with mock.patch.object(self.sender.messagebox, "showerror") as showerror:
                app.refresh_output_devices()

        self.assertEqual(app.output_device_variable.get(), "システム既定")
        self.assertEqual(app.output_device_index, None)
        self.assertEqual(app.output_device_status_label.config_calls[-1], {"text": "一覧取得失敗"})
        showerror.assert_called_once()
        self.assertIn("PortAudio unavailable", showerror.call_args[0][1])

    def test_receiver_refresh_preserves_existing_device_selection(self):
        app = self.make_receiver()
        input_devices = [
            {"index": 4, "name": "Realtek Microphone", "is_default": False},
            {"index": 7, "name": "USB Input", "is_default": True},
        ]
        with mock.patch.object(self.receiver, "query_audio_devices", return_value=input_devices):
            app.refresh_input_devices()

        self.assertEqual(app.input_device_variable.get(), "[4] Realtek Microphone")
        self.assertEqual(app.input_device_index, 4)
        self.assertEqual(app.input_device_combobox.values[0], "システム既定")

    def test_receiver_refresh_falls_back_to_new_default_when_selection_disappears(self):
        app = self.make_receiver()
        remaining = [{"index": 7, "name": "USB Input", "is_default": True}]
        with mock.patch.object(self.receiver, "query_audio_devices", return_value=remaining):
            app.refresh_input_devices()

        self.assertEqual(app.input_device_variable.get(), "[7] USB Input (default)")
        self.assertEqual(app.input_device_index, 7)

    def test_receiver_refresh_failure_resets_to_system_default_and_reports_error(self):
        app = self.make_receiver()
        with mock.patch.object(
            self.receiver, "query_audio_devices", side_effect=RuntimeError("PortAudio unavailable")
        ):
            with mock.patch.object(self.receiver.messagebox, "showerror") as showerror:
                app.refresh_input_devices()

        self.assertEqual(app.input_device_variable.get(), "システム既定")
        self.assertIsNone(app.input_device_index)
        showerror.assert_called_once()
        self.assertIn("PortAudio unavailable", showerror.call_args[0][1])



class FakeTextArea:
    def get(self, *args):
        return "CQ TEST\n"


class AudioDeviceSelectionErrorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sender = load_sender()
        cls.receiver = load_receiver()

    def test_sender_reports_selection_that_is_no_longer_in_the_device_list(self):
        app = self.sender.MorseTelegraphApp.__new__(self.sender.MorseTelegraphApp)
        app.text_area = FakeTextArea()
        app._closing = False
        app._playback_thread = None
        app.output_device_variable = FakeVariable("[4] Removed device")
        app.output_device_by_label = {"システム既定": None}

        with mock.patch.object(self.sender.messagebox, "showerror") as showerror:
            with mock.patch.object(self.sender.threading, "Thread") as thread_factory:
                app.play_morse_message()

        showerror.assert_called_once()
        self.assertIn("一覧から選択", showerror.call_args[0][1])
        thread_factory.assert_not_called()

    def test_receiver_reports_stream_open_failure_for_selected_device(self):
        app = self.receiver.MorseDecoderApp.__new__(self.receiver.MorseDecoderApp)
        app.is_decoding = False
        app.audio_thread = None
        app.input_device_variable = FakeVariable("[4] Removed device")
        app.input_device_by_label = {"システム既定": None, "[4] Removed device": 4}

        with mock.patch.object(
            self.receiver.sd, "InputStream", side_effect=RuntimeError("device unavailable")
        ):
            with mock.patch.object(self.receiver.messagebox, "showerror") as showerror:
                app.start_decoding()

        showerror.assert_called_once()
        self.assertIn("device unavailable", showerror.call_args[0][1])


if __name__ == "__main__":
    unittest.main()
