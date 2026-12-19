"""Tests for shared audio settings and stream lifecycle."""

import ast
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]


def load_audio_module():
    numpy_stub = types.ModuleType("numpy")
    sounddevice_stub = types.ModuleType("sounddevice")
    sounddevice_stub.OutputStream = mock.Mock()
    with mock.patch.object(sys, "path", [str(ROOT)] + sys.path):
        with mock.patch.dict(
            sys.modules,
            {"numpy": numpy_stub, "sounddevice": sounddevice_stub},
        ):
            spec = importlib.util.spec_from_file_location(
                "morse_audio_under_test", ROOT / "morse_audio.py"
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    return module


class FakeBuffer:
    def __init__(self):
        self.reshape_calls = []

    def reshape(self, *shape):
        self.reshape_calls.append(shape)
        return ("reshaped", shape)


class FakeStream:
    def __init__(self, start_error=None, stop_error=None, close_error=None):
        self.start_error = start_error
        self.stop_error = stop_error
        self.close_error = close_error
        self.start_calls = 0
        self.write_calls = []
        self.stop_calls = 0
        self.close_calls = 0

    def start(self):
        self.start_calls += 1
        if self.start_error:
            raise self.start_error

    def write(self, data):
        self.write_calls.append(data)

    def stop(self):
        self.stop_calls += 1
        if self.stop_error:
            raise self.stop_error

    def close(self):
        self.close_calls += 1
        if self.close_error:
            raise self.close_error


class AudioSettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_audio_module()

    def test_default_settings_are_valid(self):
        self.module.validate_audio_settings(44100, 882)

    def test_samplerate_and_frequency_must_be_positive_integers(self):
        for samplerate, frequency in ((0, 882), (44100, 0), (44100.0, 882), (44100, True)):
            with self.subTest(samplerate=samplerate, frequency=frequency):
                with self.assertRaises((TypeError, ValueError)):
                    self.module.validate_audio_settings(samplerate, frequency)

    def test_frequency_must_be_below_nyquist(self):
        with self.assertRaises(ValueError):
            self.module.validate_audio_settings(44100, 22050)
        with self.assertRaises(ValueError):
            self.module.validate_audio_settings(44100, 30000)

    def test_amplitude_must_be_finite_and_between_zero_and_one(self):
        for amplitude in (-0.1, 1.1, float("inf"), float("nan")):
            with self.subTest(amplitude=amplitude):
                with self.assertRaises(ValueError):
                    self.module.validate_audio_settings(44100, 882, amplitude)
        with self.assertRaises(TypeError):
            self.module.validate_audio_settings(44100, 882, "0.5")


class MorsePlayerLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_audio_module()

    def make_player(self, stream=None):
        stream = stream or FakeStream()
        with mock.patch.object(
            self.module.sd, "OutputStream", return_value=stream
        ) as factory:
            player = self.module.MorsePlayer(44100, 882)
        factory.assert_called_once_with(
            samplerate=44100, channels=1, dtype="float32", device=None
        )
        self.assertEqual(stream.start_calls, 1)
        return player, stream

    def test_selected_output_device_is_passed_to_stream(self):
        stream = FakeStream()
        with mock.patch.object(
            self.module.sd, "OutputStream", return_value=stream
        ) as factory:
            player = self.module.MorsePlayer(44100, 882, device=7)
        factory.assert_called_once_with(
            samplerate=44100, channels=1, dtype="float32", device=7
        )
        self.assertEqual(player.device, 7)

    def test_invalid_settings_do_not_open_stream(self):
        with mock.patch.object(self.module.sd, "OutputStream") as factory:
            with self.assertRaises(ValueError):
                self.module.MorsePlayer(44100, 22050)
        factory.assert_not_called()

    def test_start_failure_closes_partially_created_stream(self):
        stream = FakeStream(start_error=RuntimeError("start failed"))
        with mock.patch.object(
            self.module.sd, "OutputStream", return_value=stream
        ):
            with self.assertRaisesRegex(RuntimeError, "start failed"):
                self.module.MorsePlayer(44100, 882)
        self.assertEqual(stream.close_calls, 1)

    def test_play_sine_uses_current_phase_and_writes_mono_buffer(self):
        player, stream = self.make_player()
        buffer = FakeBuffer()
        with mock.patch.object(
            self.module, "generate_sine_wave", return_value=buffer
        ) as generator:
            player.play_sine(60)

        generator.assert_called_once_with(
            60, 882, 44100, 0.5, phase=0.0
        )
        self.assertEqual(buffer.reshape_calls, [(-1, 1)])
        self.assertEqual(stream.write_calls, [("reshaped", (-1, 1))])
        self.assertNotEqual(player._phase, 0.0)

    def test_phase_advances_through_silence(self):
        player, stream = self.make_player()
        buffer = FakeBuffer()
        with mock.patch.object(
            self.module, "generate_silence", return_value=buffer
        ) as generator:
            player.play_silence(60)

        generator.assert_called_once_with(60, 44100)
        self.assertEqual(stream.write_calls, [("reshaped", (-1, 1))])
        self.assertNotEqual(player._phase, 0.0)

    def test_close_is_idempotent(self):
        player, stream = self.make_player()
        player.close()
        player.close()
        self.assertEqual(stream.stop_calls, 1)
        self.assertEqual(stream.close_calls, 1)

    def test_close_attempts_stream_close_when_stop_fails(self):
        stream = FakeStream(stop_error=RuntimeError("stop failed"))
        player, stream = self.make_player(stream)
        with self.assertRaisesRegex(RuntimeError, "stop failed"):
            player.close()
        self.assertEqual(stream.stop_calls, 1)
        self.assertEqual(stream.close_calls, 1)

    def test_close_error_is_reported_when_stop_succeeds(self):
        stream = FakeStream(close_error=RuntimeError("close failed"))
        player, stream = self.make_player(stream)
        with self.assertRaisesRegex(RuntimeError, "close failed"):
            player.close()
        self.assertEqual(stream.close_calls, 1)

    def test_play_after_close_is_rejected(self):
        player, stream = self.make_player()
        player.close()
        with mock.patch.object(self.module, "generate_sine_wave") as generator:
            with self.assertRaisesRegex(RuntimeError, "closed"):
                player.play_sine(60)
        generator.assert_not_called()


class SenderAudioOwnershipTests(unittest.TestCase):
    def test_cli_and_gui_import_the_shared_player_without_duplicate_audio_code(self):
        for relative_path in (
            "morse_sound_generator/main.py",
            "morse_sound_generator/tk_main.py",
        ):
            with self.subTest(entry_point=relative_path):
                source_path = ROOT / relative_path
                tree = ast.parse(
                    source_path.read_text(encoding="utf-8"),
                    filename=str(source_path),
                )
                top_level_classes = {
                    node.name for node in tree.body
                    if isinstance(node, ast.ClassDef)
                }
                top_level_functions = {
                    node.name for node in tree.body
                    if isinstance(node, ast.FunctionDef)
                }
                imported_modules = {
                    node.module for node in tree.body
                    if isinstance(node, ast.ImportFrom)
                }

                self.assertNotIn("MorsePlayer", top_level_classes)
                self.assertNotIn("generate_sine_wave", top_level_functions)
                self.assertNotIn("generate_silence", top_level_functions)
                self.assertIn("morse_audio", imported_modules)



if __name__ == "__main__":
    unittest.main()
