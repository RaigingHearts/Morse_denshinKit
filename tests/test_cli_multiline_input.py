"""Tests for multiline input in the Windows sender CLI."""

import io
import sys
import types
import unittest
from unittest import mock

# The CLI module imports the shared audio engine, but this test only exercises
# keyboard input. Keep the optional PortAudio binding out of the test process.
sounddevice_stub = types.ModuleType("sounddevice")
sounddevice_stub.OutputStream = mock.Mock()
with mock.patch.dict(sys.modules, {"sounddevice": sounddevice_stub}):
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
