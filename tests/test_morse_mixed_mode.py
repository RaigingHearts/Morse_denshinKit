"""Tests for explicit sender-side International/Wabun mixed-mode encoding."""

import unittest

from morse_catalog import (
    PROFILE_AMATEUR_JOINED,
    PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
)
from morse_common import AA_PROSIGN, encode_text
from morse_mixed_mode import (
    MixedModeInputError,
    encode_mixed_mode_playback_sequence,
)
from morse_timing import LETTER_SEPARATOR, build_playback_events
from morse_wabun_text import encode_wabun_text


class MixedModeEncodingTests(unittest.TestCase):
    def test_explicit_controls_switch_between_international_and_wabun(self):
        actual = encode_mixed_mode_playback_sequence(
            "A[ホレ]カ[ラタ]B"
        )
        self.assertEqual(
            actual,
            LETTER_SEPARATOR.join(
                (".-", "-..---", ".-..", "...-.", "-...")
            ),
        )

    def test_spaces_around_controls_remain_word_boundaries(self):
        actual = encode_mixed_mode_playback_sequence(
            "A [ホレ] カ [ラタ] B"
        )
        self.assertEqual(
            actual,
            ".- -..--- .-.. ...-. -...",
        )

    def test_rata_correction_emits_same_code_without_returning_to_international(self):
        actual = encode_mixed_mode_playback_sequence(
            "[ホレ]カ[ラタ:訂正]ハ[ラタ]B"
        )
        self.assertEqual(
            actual,
            LETTER_SEPARATOR.join(
                ("-..---", ".-..", "...-.", "-...", "...-.", "-...")
            ),
        )

    def test_rata_without_hore_is_rejected_at_original_position(self):
        with self.assertRaises(MixedModeInputError) as caught:
            encode_mixed_mode_playback_sequence("AB [ラタ]")
        self.assertEqual(caught.exception.index, 3)
        self.assertEqual(caught.exception.token, "[ラタ]")

    def test_hore_while_already_in_wabun_is_rejected(self):
        with self.assertRaises(MixedModeInputError) as caught:
            encode_mixed_mode_playback_sequence("[ホレ]カ[ホレ]")
        self.assertEqual(caught.exception.index, 5)

    def test_rata_correction_outside_wabun_is_rejected(self):
        with self.assertRaises(MixedModeInputError) as caught:
            encode_mixed_mode_playback_sequence("[ラタ:訂正]")
        self.assertEqual(caught.exception.index, 0)

    def test_unbracketed_hore_and_rata_remain_wabun_kana(self):
        message = "[ホレ]ホレ ラタ[ラタ]"
        actual = encode_mixed_mode_playback_sequence(message)
        wabun_body = encode_wabun_text(
            "ホレ ラタ", active_profile=PROFILE_AMATEUR_JOINED
        ).code_sequence
        expected_patterns = (
            encode_wabun_text("[ホレ]").code_sequence
            + wabun_body
            + encode_wabun_text("[ラタ]").code_sequence
        )
        expected = []
        previous = False
        for pattern in expected_patterns:
            if pattern == " ":
                expected.append(" ")
                previous = False
            else:
                if previous:
                    expected.append(LETTER_SEPARATOR)
                expected.append(pattern)
                previous = True
        self.assertEqual(actual, "".join(expected))

    def test_line_endings_remain_aa_tokens_across_mode_segments(self):
        actual = encode_mixed_mode_playback_sequence("[ホレ]カ\nハ[ラタ]")
        self.assertIn(AA_PROSIGN, actual)
        self.assertEqual(
            build_playback_events(actual),
            build_playback_events(
                "-..---" + LETTER_SEPARATOR + ".-.." + LETTER_SEPARATOR
                + AA_PROSIGN + LETTER_SEPARATOR + "-..." + LETTER_SEPARATOR
                + "...-."
            ),
        )

    def test_abbreviated_numeric_profile_is_applied_only_to_wabun_segments(self):
        actual = encode_mixed_mode_playback_sequence(
            "A[ホレ]１２３[ラタ]B",
            active_wabun_profile=PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
        )
        expected_patterns = (
            encode_text("A")
            + list(
                encode_wabun_text(
                    "[ホレ]１２３[ラタ]",
                    active_profile=PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
                ).code_sequence
            )
            + encode_text("B")
        )
        expected = []
        previous = False
        for pattern in expected_patterns:
            if pattern == " ":
                expected.append(" ")
                previous = False
            else:
                if previous:
                    expected.append(LETTER_SEPARATOR)
                expected.append(pattern)
                previous = True
        self.assertEqual(actual, "".join(expected))

    def test_end_of_message_does_not_synthesize_rata(self):
        actual = encode_mixed_mode_playback_sequence("[ホレ]カ")
        self.assertEqual(
            actual,
            LETTER_SEPARATOR.join(("-..---", ".-..")),
        )

    def test_do_and_nj_are_hore_aliases_in_mixed_mode(self):
        canonical = encode_mixed_mode_playback_sequence("[ホレ]カ[ラタ]")
        for alias in ("[DO]", "[NJ]"):
            with self.subTest(alias=alias):
                self.assertEqual(
                    encode_mixed_mode_playback_sequence(alias + "カ[ラタ]"),
                    canonical,
                )


if __name__ == "__main__":
    unittest.main()
