import unittest

from morse_common import MORSE_CODE
from morse_decoder_codes import RECEIVER_ONLY_MAPPINGS
from morse_catalog import (
    KIND_CHARACTER, KIND_CONTROL, KIND_DAKUTEN, KIND_HANDAKUTEN, KIND_NUMBER, KIND_SYMBOL,
    NAMESPACE_INTERNATIONAL, NAMESPACE_PROSIGN, NAMESPACE_RECEIVER_ONLY, NAMESPACE_WABUN,
    PROFILE_AMATEUR_JOINED, PROFILE_JP_LEGAL, STATUS_AMBIGUOUS,
    MorseCatalog, MorseEntry,
)
from morse_decoder_codes import (
    PROSIGN_ALIASES, PROSIGN_CODE_DICT, PROSIGN_DISPLAY_VALUES, PROSIGN_SOURCE_REFS,
)
from morse_wabun_legal import (
    WABUN_LEGAL_ENTRIES, WABUN_LEGAL_CATALOG, WABUN_LEGAL_SOURCE_ID,
)


class WabunLegalCatalogTests(unittest.TestCase):
    def test_legal_table_contains_48_kana_two_marks_ten_numbers_and_eleven_symbols(self):
        self.assertEqual(len(WABUN_LEGAL_ENTRIES), 71)
        self.assertEqual(sum(item.kind == KIND_CHARACTER for item in WABUN_LEGAL_ENTRIES), 48)
        self.assertEqual(sum(item.kind in (KIND_DAKUTEN, KIND_HANDAKUTEN)
                             for item in WABUN_LEGAL_ENTRIES), 2)
        self.assertEqual(sum(item.kind == KIND_NUMBER for item in WABUN_LEGAL_ENTRIES), 10)
        self.assertEqual(sum(item.kind == KIND_SYMBOL for item in WABUN_LEGAL_ENTRIES), 11)

    def test_entries_are_legal_profile_and_have_confirmed_source_locations(self):
        for entry in WABUN_LEGAL_ENTRIES:
            with self.subTest(entry_id=entry.entry_id):
                self.assertEqual(entry.profile_ids, (PROFILE_JP_LEGAL,))
                self.assertEqual(len(entry.source_refs), 1)
                source = entry.source_refs[0]
                self.assertEqual(source.source_id, WABUN_LEGAL_SOURCE_ID)
                self.assertTrue(source.table)
                self.assertTrue(source.locator)
                self.assertEqual(source.verification_status, "confirmed")

    def test_representative_kana_and_historical_kana_assignments(self):
        expected = {
            "イ": ".-", "ル": "-.--.", "ヰ": ".-..-",
            "ヱ": ".--..", "コ": "----", "ン": ".-.-.",
        }
        for value, code in expected.items():
            with self.subTest(value=value):
                candidates = WABUN_LEGAL_CATALOG.candidates_for(code)
                self.assertIn(value, [entry.value for entry in candidates])

    def test_amateur_joined_profile_does_not_inherit_archival_legal_entries(self):
        result = WABUN_LEGAL_CATALOG.resolve(
            ".-", active_namespaces=("WABUN",),
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(result.status, "UNKNOWN")
        self.assertEqual(result.filtered_candidates, ())

    def test_dakuten_and_handakuten_are_independent_physical_entries(self):
        dakuten = WABUN_LEGAL_CATALOG.candidates_for("..")
        handakuten = WABUN_LEGAL_CATALOG.candidates_for("..--.")
        self.assertEqual([entry.value for entry in dakuten], ["゛"])
        self.assertEqual([entry.value for entry in handakuten], ["゜"])
        self.assertEqual(dakuten[0].kind, KIND_DAKUTEN)
        self.assertEqual(handakuten[0].kind, KIND_HANDAKUTEN)

    def test_legal_numbers_and_punctuation_are_exact_table_values(self):
        expected = {
            "一": ".----", "〇": "-----", "ー": ".--.-",
            "、": ".-.-.-", "」": ".-.-..",
            "（": "-.--.-", "）": ".-..-.",
            "／": "-..-.", "＝": "-...-", "＋": ".-.-.",
        }
        by_value = {entry.value: entry for entry in WABUN_LEGAL_ENTRIES}
        for value, code in expected.items():
            with self.subTest(value=value):
                self.assertEqual(by_value[value].code, code)

    def test_collisions_with_existing_international_and_receiver_extensions_are_retained(self):
        international = tuple(
            MorseEntry("international:{}".format(value), code, value,
                       NAMESPACE_INTERNATIONAL, KIND_CHARACTER)
            for value, code in MORSE_CODE.items()
        )
        receiver_only = tuple(
            MorseEntry("receiver-only:{}".format(value), code, value,
                       NAMESPACE_RECEIVER_ONLY, KIND_SYMBOL)
            for value, code in RECEIVER_ONLY_MAPPINGS.items()
        )
        ar_prosign = MorseEntry(
            "prosign:AR",
            PROSIGN_CODE_DICT["AR"],
            PROSIGN_DISPLAY_VALUES["AR"],
            NAMESPACE_PROSIGN,
            KIND_CONTROL,
            source_refs=PROSIGN_SOURCE_REFS["AR"],
            aliases=PROSIGN_ALIASES["AR"],
        )
        combined = MorseCatalog(
            international + receiver_only + (ar_prosign,) + WABUN_LEGAL_ENTRIES
        )

        checks = (
            (".-", ("A", "イ")),
            ("-...-", ("=", "メ", "＝")),
            (".-.-.-", (".", "、")),
            (".-.-.", ("[AR]（メッセージ終了）", "ン", "＋")),
            ("-.--.", ("(", "ル")),
            ("-.--.-", (")", "（")),
            # The quotation mark is independently present in both the receiver-only\n            # ITU source and the archival legal table; retain both source entries.\n            (".-..-.", ("“”", "）", "“”")),
            ("-..-.", ("/", "モ", "／")),
            ("-..-", ("X", "マ", "×")),
            ("--.", ("G", "リ")),
            ("..", ("I", "゛")),
            ("-----", ("0", "〇")),
            (".--.-.", ("@", "＠")),
        )
        for digit, code in zip("1234567890", (
            ".----", "..---", "...--", "....-", ".....",
            "-....", "--...", "---..", "----.", "-----",
        )):
            checks += ((code, (digit, "一二三四五六七八九〇"[int(digit) - 1]
                               if digit != "0" else "〇")),)
        for code, expected_values in checks:
            with self.subTest(code=code):
                result = combined.resolve(code)
                self.assertEqual(result.status, STATUS_AMBIGUOUS if len(expected_values) > 1 else "CONFIRMED")
                self.assertEqual(
                    tuple(entry.value for entry in result.original_candidates),
                    expected_values,
                )


if __name__ == "__main__":
    unittest.main()
