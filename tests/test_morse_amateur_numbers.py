import unittest

from morse_catalog import (
    KIND_NUMBER,
    NAMESPACE_AMATEUR_NUMERIC,
    NAMESPACE_INTERNATIONAL,
    NAMESPACE_APPLICATION_CONTROL,
    NAMESPACE_PROSIGN,
    NAMESPACE_RECEIVER_ONLY,
    NAMESPACE_WABUN,
    PROFILE_AMATEUR_JOINED,
    PROFILE_AMATEUR_NUMERIC,
)
from morse_amateur_numbers import AMATEUR_NUMERIC_ENTRIES
from morse_decoder_catalog import (
    INTERNATIONAL_RECEIVE_NAMESPACES,
    build_receiver_catalog,
)
import morse_wabun_text
from morse_wabun_text import (
    UnsupportedWabunCharacter,
    encode_wabun_text,
    normalize_wabun_text,
)


class AmateurNumericCatalogTests(unittest.TestCase):
    def test_numeric_entries_are_direct_digits_with_separate_provenance(self):
        self.assertEqual(len(AMATEUR_NUMERIC_ENTRIES), 10)
        by_value = {entry.value: entry for entry in AMATEUR_NUMERIC_ENTRIES}
        self.assertEqual(set(by_value), set("0123456789"))
        for value, entry in by_value.items():
            self.assertEqual(entry.aliases, (chr(ord(value) + 0xFEE0),))
            with self.subTest(value=value):
                self.assertEqual(entry.value, value)
                self.assertEqual(entry.kind, KIND_NUMBER)
                self.assertEqual(entry.namespace, NAMESPACE_AMATEUR_NUMERIC)
                self.assertEqual(entry.profile_ids, (PROFILE_AMATEUR_NUMERIC,))
                self.assertEqual(len(entry.source_refs), 4)
                self.assertTrue(all(ref.verification_status == "confirmed"
                                    for ref in entry.source_refs))

    def test_encoder_has_no_arabic_to_kanji_alias_table(self):
        self.assertFalse(hasattr(morse_wabun_text, "ARABIC_DIGIT_TO_NUMBER_ENTRY"))

    def test_ordinary_digits_encode_by_direct_token_lookup(self):
        expected = ("-----", ".----", "..---", "...--", "....-", ".....",
                    "-....", "--...", "---..", "----.")
        for text in ("0123456789", "０１２３４５６７８９"):
            with self.subTest(text=text):
                result = encode_wabun_text(text, active_profile=PROFILE_AMATEUR_JOINED)
                self.assertEqual(result.normalized_text, text)
                normalized = normalize_wabun_text(
                    text, active_profile=PROFILE_AMATEUR_JOINED
                )
                self.assertEqual(normalized.send_tokens, tuple(text))
                self.assertEqual(result.code_sequence, expected)

    def test_numeric_only_profile_is_independent_from_legal_kanji_numbers(self):
        result = encode_wabun_text("123", active_profile=PROFILE_AMATEUR_NUMERIC)
        self.assertEqual(result.code_sequence, (".----", "..---", "...--"))
        with self.assertRaises(UnsupportedWabunCharacter):
            encode_wabun_text("一", active_profile=PROFILE_AMATEUR_NUMERIC)

    def test_international_receive_namespace_set_includes_all_ordinary_digits(self):
        catalog = build_receiver_catalog()
        self.assertIn(NAMESPACE_INTERNATIONAL, INTERNATIONAL_RECEIVE_NAMESPACES)
        self.assertIn(NAMESPACE_AMATEUR_NUMERIC, INTERNATIONAL_RECEIVE_NAMESPACES)
        self.assertNotIn(NAMESPACE_WABUN, INTERNATIONAL_RECEIVE_NAMESPACES)
        # Application controls are included so a confirmed HORE can be recognized
        # while the receiver is still in International mode.
        self.assertIn(NAMESPACE_APPLICATION_CONTROL, INTERNATIONAL_RECEIVE_NAMESPACES)

        expected_codes = (
            "-----", ".----", "..---", "...--", "....-",
            ".....", "-....", "--...", "---..", "----.",
        )
        for digit, fullwidth, code in zip(
            "0123456789", "０１２３４５６７８９", expected_codes
        ):
            with self.subTest(digit=digit):
                result = catalog.resolve(
                    code, active_namespaces=INTERNATIONAL_RECEIVE_NAMESPACES
                )
                self.assertEqual(
                    {entry.value for entry in result.filtered_candidates},
                    {digit},
                )
                self.assertEqual(
                    {entry.namespace for entry in result.filtered_candidates},
                    {NAMESPACE_AMATEUR_NUMERIC},
                )

    def test_receiver_uses_numeric_candidates_without_legal_kanji_aliases(self):
        catalog = build_receiver_catalog()
        # Match the GUI's actual amateur-joined receive namespace set.
        active_namespaces = (
            NAMESPACE_WABUN,
            NAMESPACE_APPLICATION_CONTROL,
            NAMESPACE_AMATEUR_NUMERIC,
            NAMESPACE_PROSIGN,
            NAMESPACE_RECEIVER_ONLY,
        )
        result = catalog.resolve(
            ".----",
            active_namespaces=active_namespaces,
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(
            {entry.value for entry in result.filtered_candidates},
            {"1"},
        )
        self.assertEqual(
            {entry.namespace for entry in result.filtered_candidates},
            {NAMESPACE_AMATEUR_NUMERIC},
        )
        self.assertNotIn(NAMESPACE_INTERNATIONAL, active_namespaces)

        international_letter = catalog.resolve(
            ".-",
            active_namespaces=active_namespaces,
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertNotIn(
            "A", [entry.value for entry in international_letter.filtered_candidates]
        )


if __name__ == "__main__":
    unittest.main()
