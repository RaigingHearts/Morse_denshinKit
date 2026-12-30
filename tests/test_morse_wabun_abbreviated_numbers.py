import unittest

from morse_catalog import (
    NAMESPACE_AMATEUR_NUMERIC,
    NAMESPACE_WABUN_ABBREVIATED_NUMERIC,
    PROFILE_AMATEUR_JOINED,
    PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
    PROFILE_WABUN_ABBREVIATED_NUMERIC,
)
from morse_decoder_catalog import (
    AMATEUR_WABUN_ABBREVIATED_NUMERIC_RECEIVE_NAMESPACES,
    AMATEUR_WABUN_RECEIVE_NAMESPACES,
    build_receiver_catalog,
)
from morse_wabun_abbreviated_numbers import WABUN_ABBREVIATED_NUMERIC_ENTRIES
from morse_wabun_text import encode_wabun_text
from morse_encoding import (
    MODE_WABUN_AMATEUR_ABBREVIATED_NUMERIC,
    encode_playback_sequence,
)
from morse_timing import LETTER_SEPARATOR


class WabunAbbreviatedNumericTests(unittest.TestCase):
    def test_entries_are_separate_and_keep_ascii_and_fullwidth_values(self):
        self.assertEqual(len(WABUN_ABBREVIATED_NUMERIC_ENTRIES), 20)
        self.assertEqual(
            {entry.value for entry in WABUN_ABBREVIATED_NUMERIC_ENTRIES},
            set("0123456789") | set("０１２３４５６７８９"),
        )
        self.assertEqual(
            {entry.namespace for entry in WABUN_ABBREVIATED_NUMERIC_ENTRIES},
            {NAMESPACE_WABUN_ABBREVIATED_NUMERIC},
        )
        self.assertTrue(all(
            entry.profile_ids == (PROFILE_WABUN_ABBREVIATED_NUMERIC,)
            for entry in WABUN_ABBREVIATED_NUMERIC_ENTRIES
        ))
        self.assertTrue(all(len(entry.source_refs) == 3
                            for entry in WABUN_ABBREVIATED_NUMERIC_ENTRIES))

    def test_abbreviated_profile_encodes_digits_directly(self):
        expected = ("-", ".-", "..-", "...-", "....-", ".....",
                    "-....", "-...", "-..", "-.")
        for text in ("0123456789", "０１２３４５６７８９"):
            with self.subTest(text=text):
                result = encode_wabun_text(
                    text, active_profile=PROFILE_WABUN_ABBREVIATED_NUMERIC
                )
                self.assertEqual(result.code_sequence, expected)

    def test_wabun_combined_profile_encodes_kana_and_abbreviated_digits(self):
        result = encode_wabun_text(
            "カ1",
            active_profile=PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
        )
        self.assertEqual(result.code_sequence, (".-..", ".-"))

    def test_default_joined_profile_keeps_ordinary_digits(self):
        result = encode_wabun_text("1", active_profile=PROFILE_AMATEUR_JOINED)
        self.assertEqual(result.code_sequence, (".----",))

    def test_explicit_sender_mode_uses_abbreviated_numbers(self):
        self.assertEqual(
            encode_playback_sequence(
                "カ1", mode=MODE_WABUN_AMATEUR_ABBREVIATED_NUMERIC
            ),
            ".-.." + LETTER_SEPARATOR + ".-",
        )

    def test_wabun_control_tokens_remain_available_in_abbreviated_mode(self):
        result = encode_wabun_text(
            "[ホレ]1[ラタ]",
            active_profile=PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
        )
        self.assertEqual(result.code_sequence, ("-..---", ".-", "...-."))

    def test_abbreviated_receive_namespace_is_opt_in_and_separate(self):
        catalog = build_receiver_catalog()
        self.assertIn(
            NAMESPACE_WABUN_ABBREVIATED_NUMERIC,
            AMATEUR_WABUN_ABBREVIATED_NUMERIC_RECEIVE_NAMESPACES,
        )
        self.assertNotIn(
            NAMESPACE_AMATEUR_NUMERIC,
            AMATEUR_WABUN_ABBREVIATED_NUMERIC_RECEIVE_NAMESPACES,
        )
        self.assertNotIn(
            NAMESPACE_WABUN_ABBREVIATED_NUMERIC,
            AMATEUR_WABUN_RECEIVE_NAMESPACES,
        )
        result = catalog.resolve(
            ".-",
            active_namespaces=AMATEUR_WABUN_ABBREVIATED_NUMERIC_RECEIVE_NAMESPACES,
            active_profile=PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
        )
        values = {entry.value for entry in result.filtered_candidates}
        self.assertIn("1", values)
        self.assertIn("イ", values)


if __name__ == "__main__":
    unittest.main()
