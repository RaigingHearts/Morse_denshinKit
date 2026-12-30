"""Tests for Unicode and multiline input in the Windows sender CLI."""

import io
import sys
import types
import unittest
from unittest import mock

# The CLI module imports the shared audio engine, but this test only exercises
# keyboard input. Replace that module before importing the CLI.
audio_stub = types.ModuleType("morse_audio")
audio_stub.DEFAULT_FREQUENCY = 882
audio_stub.DEFAULT_SAMPLERATE = 44100
audio_stub.MorsePlayer = mock.Mock()
audio_stub.validate_audio_settings = mock.Mock()
with mock.patch.dict(sys.modules, {"morse_audio": audio_stub}):
    from morse_sound_generator import main as cli


class FakeMsvcrt:
    def __init__(self, keys):
        self.keys = list(keys)

    def kbhit(self):
        return bool(self.keys)

    def getwch(self):
        return self.keys.pop(0)


class CliInputTests(unittest.TestCase):
    def read_keys(self, keys):
        keyboard = FakeMsvcrt(keys)
        output = io.StringIO()

        with mock.patch.object(cli, "msvcrt", keyboard):
            with mock.patch.object(cli.sys, "stdout", output):
                with mock.patch.object(cli.time, "sleep"):
                    message = cli.interruptible_input("")

        return message, output.getvalue()

    def test_ctrl_j_inserts_line_break_and_enter_submits_message(self):
        message, output = self.read_keys(["A", "\n", "B", "\r"])

        self.assertEqual(message, "A\nB")
        self.assertEqual(output, "A\nB\n")

    def test_japanese_characters_are_preserved_as_unicode(self):
        message, output = self.read_keys(["あ", "漢", "\r"])

        self.assertEqual(message, "あ漢")
        self.assertEqual(output, "あ漢\n")

    def test_backspace_removes_one_unicode_character(self):
        message, output = self.read_keys(["カ", "キ", "\x08", "1", "\r"])

        self.assertEqual(message, "カ1")
        self.assertEqual(output, "カキ\b \b1\n")

    def test_ctrl_c_raises_keyboard_interrupt(self):
        keyboard = FakeMsvcrt(["\x03"])

        with mock.patch.object(cli, "msvcrt", keyboard):
            with mock.patch.object(cli.sys, "stdout", io.StringIO()):
                with self.assertRaises(KeyboardInterrupt):
                    cli.interruptible_input("")


    def test_japanese_wabun_text_uses_shared_encoder_from_cli_wrapper(self):
        self.assertEqual(
            cli.morse("テスト", cli.MODE_WABUN_AMATEUR_JOINED),
            ".-.--\001---.-\001..-..",
        )

    def test_abbreviated_numeric_mode_encodes_japanese_and_digit(self):
        self.assertEqual(
            cli.morse("カ1", cli.MODE_WABUN_AMATEUR_ABBREVIATED_NUMERIC),
            ".-..\001.-",
        )

    def test_unsupported_character_error_ends_with_real_newline(self):
        scenarios = (
            (["main.py"], "🙂"),
            (["main.py", "-m", "amateur-joined"], "漢"),
        )

        for argv, unsupported in scenarios:
            stdout = io.StringIO()
            stderr = io.StringIO()

            with mock.patch.object(cli.sys, "argv", argv):
                with mock.patch.object(cli.sys, "stdout", stdout):
                    with mock.patch.object(cli.sys, "stderr", stderr):
                        with mock.patch.object(cli, "validate_audio_settings"):
                            with mock.patch.object(
                                cli,
                                "interruptible_input",
                                side_effect=[unsupported, KeyboardInterrupt],
                            ):
                                cli.main()

            error_output = stderr.getvalue()
            self.assertIn(unsupported, error_output)
            self.assertTrue(error_output.endswith("\n"))
            self.assertFalse(error_output.endswith("\\n"))


if __name__ == "__main__":
    unittest.main()
