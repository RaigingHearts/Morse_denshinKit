"""Tests for multiline input in the Windows sender CLI."""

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

    def getch(self):
        return self.keys.pop(0)


class FakeStdin:
    encoding = "utf-8"


class CliMultilineInputTests(unittest.TestCase):
    def test_ctrl_j_inserts_line_break_and_enter_submits_message(self):
        keyboard = FakeMsvcrt([b"A", b"\n", b"B", b"\r"])
        output = io.StringIO()

        with mock.patch.object(cli, "msvcrt", keyboard):
            with mock.patch.object(cli.sys, "stdin", FakeStdin()):
                with mock.patch.object(cli.sys, "stdout", output):
                    with mock.patch.object(cli.time, "sleep"):
                        message = cli.interruptible_input("")

        self.assertEqual(message, "A\nB")
        self.assertEqual(output.getvalue(), "A\nB\n")


if __name__ == "__main__":
    unittest.main()
