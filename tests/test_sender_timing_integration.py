"""Integration tests that keep the CLI and GUI on the shared timing engine."""

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

from morse_timing import LETTER_SEPARATOR, build_playback_events
from morse_encoding import (
    MODE_WABUN_AMATEUR_JOINED,
    MODE_MIXED_AMATEUR_JOINED,
    MODE_MIXED_WABUN_ABBREVIATED_NUMERIC,
)


ROOT = Path(__file__).resolve().parents[1]
SENDER_DIR = ROOT / "morse_sound_generator"


def load_sender_module(name, path):
    numpy_stub = types.ModuleType("numpy")
    sounddevice_stub = types.ModuleType("sounddevice")
    msvcrt_stub = types.ModuleType("msvcrt")
    dependencies = {
        "numpy": numpy_stub,
        "sounddevice": sounddevice_stub,
        "msvcrt": msvcrt_stub,
    }
    with mock.patch.object(sys, "path", [str(ROOT), str(SENDER_DIR)] + sys.path):
        with mock.patch.dict(sys.modules, dependencies):
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    return module


class RecordingPlayer:
    def __init__(self):
        self.events = []

    def play_sine(self, duration_ms):
        self.events.append(("tone", duration_ms))

    def play_silence(self, duration_ms):
        self.events.append(("silence", duration_ms))


class SenderTimingIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cli = load_sender_module(
            "morse_cli_timing_under_test",
            SENDER_DIR / "main.py",
        )
        cls.gui = load_sender_module(
            "morse_gui_timing_under_test",
            SENDER_DIR / "tk_main.py",
        )

    def test_cli_and_gui_encode_line_breaks_as_the_same_aa_prosign(self):
        message = "A\nB"

        cli_sequence = self.cli.morse(message)
        gui_sequence = self.gui.morse(message)

        self.assertEqual(cli_sequence, gui_sequence)
        self.assertEqual(
            build_playback_events(cli_sequence),
            build_playback_events(gui_sequence),
        )

    def test_cli_and_gui_encode_amateur_wabun_mode_identically(self):
        message = "ガパ"
        cli_sequence = self.cli.morse(message, MODE_WABUN_AMATEUR_JOINED)
        gui_sequence = self.gui.morse(message, MODE_WABUN_AMATEUR_JOINED)

        self.assertEqual(cli_sequence, gui_sequence)
        self.assertEqual(
            cli_sequence,
            ".-.." + LETTER_SEPARATOR + ".." + LETTER_SEPARATOR
            + "-..." + LETTER_SEPARATOR + "..--.",
        )
        self.assertEqual(
            build_playback_events(cli_sequence),
            build_playback_events(gui_sequence),
        )

    def test_cli_and_gui_encode_amateur_wabun_controls_identically(self):
        message = "[ホレ][ラタ]"
        cli_sequence = self.cli.morse(message, MODE_WABUN_AMATEUR_JOINED)
        gui_sequence = self.gui.morse(message, MODE_WABUN_AMATEUR_JOINED)

        expected = "-..---" + LETTER_SEPARATOR + "...-."
        self.assertEqual(cli_sequence, expected)
        self.assertEqual(gui_sequence, expected)
        self.assertEqual(
            build_playback_events(cli_sequence),
            build_playback_events(gui_sequence),
        )

    def test_cli_and_gui_send_japanese_full_stop_in_wabun_and_composite_modes(self):
        cases = (
            ("。", MODE_WABUN_AMATEUR_JOINED, ".-.-.-"),
            ("[ホレ]カ。[ラタ]", MODE_MIXED_AMATEUR_JOINED,
             "-..---" + LETTER_SEPARATOR + ".-.." + LETTER_SEPARATOR
             + ".-.-.-" + LETTER_SEPARATOR + "...-."),
            ("A[ホレ]。[ラタ]B", MODE_MIXED_WABUN_ABBREVIATED_NUMERIC,
             ".-" + LETTER_SEPARATOR + "-..---" + LETTER_SEPARATOR
             + ".-.-.-" + LETTER_SEPARATOR + "...-." + LETTER_SEPARATOR + "-..."),
        )
        for message, mode, expected in cases:
            with self.subTest(message=message, mode=mode):
                cli_sequence = self.cli.morse(message, mode)
                gui_sequence = self.gui.morse(message, mode)
                self.assertEqual(cli_sequence, expected)
                self.assertEqual(gui_sequence, expected)
                self.assertEqual(
                    build_playback_events(cli_sequence),
                    build_playback_events(gui_sequence),
                )

    def test_cli_and_gui_encode_mixed_mode_identically(self):
        message = "A [ホレ] カ [ラタ] B"
        cli_sequence = self.cli.morse(message, MODE_MIXED_AMATEUR_JOINED)
        gui_sequence = self.gui.morse(message, MODE_MIXED_AMATEUR_JOINED)

        self.assertEqual(cli_sequence, gui_sequence)
        self.assertEqual(
            build_playback_events(cli_sequence),
            build_playback_events(gui_sequence),
        )

    def test_cli_and_gui_encode_mixed_abbreviated_numeric_mode_identically(self):
        message = "A[ホレ]１２３[ラタ]B"
        cli_sequence = self.cli.morse(
            message, MODE_MIXED_WABUN_ABBREVIATED_NUMERIC
        )
        gui_sequence = self.gui.morse(
            message, MODE_MIXED_WABUN_ABBREVIATED_NUMERIC
        )

        self.assertEqual(cli_sequence, gui_sequence)
        self.assertEqual(
            build_playback_events(cli_sequence),
            build_playback_events(gui_sequence),
        )

    def test_cli_mixed_mode_flags_select_the_matching_wabun_profile(self):
        cases = (
            ("mixed", MODE_MIXED_AMATEUR_JOINED, "A[ホレ]カ[ラタ]B"),
            (
                "mixed-abbreviated-numeric",
                MODE_MIXED_WABUN_ABBREVIATED_NUMERIC,
                "A[ホレ]１２３[ラタ]B",
            ),
        )
        for option, mode, message in cases:
            with self.subTest(option=option):
                player = mock.Mock()
                with mock.patch.object(
                    self.cli.sys, "argv", ["morse-sender", "-m", option]
                ):
                    with mock.patch.object(
                        self.cli,
                        "interruptible_input",
                        side_effect=[message, KeyboardInterrupt],
                    ):
                        with mock.patch.object(
                            self.cli, "MorsePlayer", return_value=player
                        ):
                            with mock.patch.object(
                                self.cli, "play"
                            ) as play:
                                self.cli.main()

                play.assert_called_once_with(self.cli.morse(message, mode), player)
                player.close.assert_called_once_with()

    def test_cli_and_gui_emit_identical_timing_events(self):
        sequence = ".-" + "\001" + "... " + "-."
        cli_player = RecordingPlayer()
        gui_player = RecordingPlayer()

        self.cli.play(sequence, cli_player)
        self.gui.play_morse_sequence(sequence, gui_player)

        self.assertEqual(cli_player.events, gui_player.events)
        self.assertEqual(
            cli_player.events,
            [
                ("tone", 60),
                ("silence", 60),
                ("tone", 180),
                ("silence", 180),
                ("tone", 60),
                ("silence", 60),
                ("tone", 60),
                ("silence", 60),
                ("tone", 60),
                ("silence", 420),
                ("tone", 180),
                ("silence", 60),
                ("tone", 60),
            ],
        )


if __name__ == "__main__":
    unittest.main()
