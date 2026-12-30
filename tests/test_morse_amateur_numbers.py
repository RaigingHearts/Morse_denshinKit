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
    PROFILE_JP_LEGAL,
)
from morse_amateur_numbers import AMATEUR_NUMERIC_ENTRIES
from morse_decoder_catalog import build_receiver_catalog
import morse_wabun_text
from morse_wabun_text import (
    UnsupportedWabunCharacter,
    encode_wabun_text,
    normalize_wabun_text,
)


class AmateurNumericCatalogTests(unittest.TestCase):
    def test_numeric_entries_are_direct_digits_with_separate_provenance(self):
        self.assertEqual(len(AMATEUR_NUMERIC_ENTRIES), 20)
        by_value = {entry.value: entry for entry in AMATEUR_NUMERIC_ENTRIES}
        self.assertEqual(set(by_value), set("0123456789") | set("０１２３４５６７８９"))
        for value, entry in by_value.items():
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

    def test_legal_profile_does_not_borrow_ordinary_digit_entries(self):
        for text in ("1", "１"):
            with self.subTest(text=text):
                with self.assertRaises(UnsupportedWabunCharacter):
                    encode_wabun_text(text, active_profile=PROFILE_JP_LEGAL)

    def test_numeric_only_profile_is_independent_from_legal_kanji_numbers(self):
        result = encode_wabun_text("123", active_profile=PROFILE_AMATEUR_NUMERIC)
        self.assertEqual(result.code_sequence, (".----", "..---", "...--"))
        with self.assertRaises(UnsupportedWabunCharacter):
            encode_wabun_text("一", active_profile=PROFILE_AMATEUR_NUMERIC)

    def test_receiver_keeps_kanji_and_arabic_candidates_separate(self):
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
            {"一", "1", "１"},
        )
        self.assertEqual(
            {entry.namespace for entry in result.filtered_candidates},
            {NAMESPACE_WABUN, NAMESPACE_AMATEUR_NUMERIC},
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
