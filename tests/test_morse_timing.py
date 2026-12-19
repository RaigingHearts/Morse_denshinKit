"""Tests for the shared Morse sender timing contract."""

import unittest

from morse_timing import (
    DEFAULT_DOT_DURATION_MS,
    LETTER_SEPARATOR,
    build_playback_events,
    play_sequence,
)


class RecordingPlayer:
    def __init__(self):
        self.events = []

    def play_sine(self, duration_ms):
        self.events.append(("tone", duration_ms))

    def play_silence(self, duration_ms):
        self.events.append(("silence", duration_ms))


class MorsePlaybackTimingTests(unittest.TestCase):
    def test_dot_has_one_unit_tone_and_no_trailing_gap(self):
        self.assertEqual(
            build_playback_events("."),
            [("tone", DEFAULT_DOT_DURATION_MS)],
        )

    def test_dah_tone_is_three_units(self):
        self.assertEqual(
            build_playback_events("-"),
            [("tone", 3 * DEFAULT_DOT_DURATION_MS)],
        )

    def test_elements_inside_one_letter_have_one_unit_gap(self):
        self.assertEqual(
            build_playback_events(".-"),
            [
                ("tone", 60),
                ("silence", 60),
                ("tone", 180),
            ],
        )

    def test_letter_boundary_has_three_unit_gap(self):
        self.assertEqual(
            build_playback_events("." + LETTER_SEPARATOR + "-"),
            [
                ("tone", 60),
                ("silence", 180),
                ("tone", 180),
            ],
        )

    def test_word_boundary_has_seven_unit_gap(self):
        self.assertEqual(
            build_playback_events(". -"),
            [
                ("tone", 60),
                ("silence", 420),
                ("tone", 180),
            ],
        )

    def test_aa_prosign_is_one_token_without_an_inter_character_gap_inside(self):
        from morse_common import AA_PROSIGN

        self.assertEqual(
            build_playback_events(AA_PROSIGN),
            [
                ("tone", 60),
                ("silence", 60),
                ("tone", 180),
                ("silence", 60),
                ("tone", 60),
                ("silence", 60),
                ("tone", 180),
            ],
        )

    def test_aa_prosign_has_normal_character_spacing_on_both_sides(self):
        from morse_common import AA_PROSIGN

        self.assertEqual(
            build_playback_events("." + LETTER_SEPARATOR + AA_PROSIGN + LETTER_SEPARATOR + "-"),
            [
                ("tone", 60), ("silence", 180),
                ("tone", 60), ("silence", 60), ("tone", 180),
                ("silence", 60), ("tone", 60), ("silence", 60), ("tone", 180),
                ("silence", 180), ("tone", 180),
            ],
        )

    def test_repeated_aa_tokens_preserve_blank_lines(self):
        from morse_common import AA_PROSIGN

        self.assertEqual(
            build_playback_events(AA_PROSIGN + LETTER_SEPARATOR + AA_PROSIGN),
            [
                ("tone", 60), ("silence", 60), ("tone", 180),
                ("silence", 60), ("tone", 60), ("silence", 60), ("tone", 180),
                ("silence", 180),
                ("tone", 60), ("silence", 60), ("tone", 180),
                ("silence", 60), ("tone", 60), ("silence", 60), ("tone", 180),
            ],
        )

    def test_custom_dot_duration_scales_all_timing_units(self):
        self.assertEqual(
            build_playback_events(".-" + LETTER_SEPARATOR + ". -", 100),
            [
                ("tone", 100),
                ("silence", 100),
                ("tone", 300),
                ("silence", 300),
                ("tone", 100),
                ("silence", 700),
                ("tone", 300),
            ],
        )

    def test_play_sequence_dispatches_events_to_player(self):
        player = RecordingPlayer()
        play_sequence(".-" + LETTER_SEPARATOR + ".", player)
        self.assertEqual(
            player.events,
            [
                ("tone", 60),
                ("silence", 60),
                ("tone", 180),
                ("silence", 180),
                ("tone", 60),
            ],
        )

    def test_empty_sequence_is_valid_and_silent(self):
        self.assertEqual(build_playback_events(""), [])

    def test_invalid_symbols_are_rejected_before_playback(self):
        player = RecordingPlayer()
        with self.assertRaises(ValueError):
            play_sequence(".x", player)
        self.assertEqual(player.events, [])

    def test_malformed_separators_are_rejected(self):
        for sequence in (
            LETTER_SEPARATOR + ".",
            "." + LETTER_SEPARATOR,
            ".  -",
            ". " + LETTER_SEPARATOR + "-",
        ):
            with self.subTest(sequence=sequence):
                with self.assertRaises(ValueError):
                    build_playback_events(sequence)

    def test_dot_duration_must_be_positive_integer(self):
        for duration in (0, -1):
            with self.subTest(duration=duration):
                with self.assertRaises(ValueError):
                    build_playback_events(".", duration)
        for duration in (True, 1.5, "60"):
            with self.subTest(duration=duration):
                with self.assertRaises(TypeError):
                    build_playback_events(".", duration)


if __name__ == "__main__":
    unittest.main()
