import unittest

from morse_catalog import (
    KIND_CONTROL,
    NAMESPACE_APPLICATION_CONTROL,
    NAMESPACE_WABUN,
    PROFILE_AMATEUR_JOINED,
    PROFILE_JP_LEGAL,
)
from morse_decoder_catalog import build_receiver_catalog
from morse_wabun_amateur import (
    AMATEUR_WABUN_CONTROL_ENTRIES,
    AMATEUR_WABUN_CATALOG,
)
from morse_wabun_text import (
    UnsupportedWabunCharacter,
    encode_wabun_text,
    encode_wabun_playback_sequence,
    normalize_wabun_text,
)
from morse_timing import LETTER_SEPARATOR


class AmateurWabunControlCatalogTests(unittest.TestCase):
    def test_control_entries_have_exact_codes_and_amateur_only_provenance(self):
        expected = {
            "[ホレ]": "-..---",
            "[ラタ]": "...-.",
        }
        self.assertEqual(len(AMATEUR_WABUN_CONTROL_ENTRIES), 2)
        for entry in AMATEUR_WABUN_CONTROL_ENTRIES:
            with self.subTest(value=entry.value):
                self.assertEqual(entry.code, expected[entry.value])
                self.assertEqual(entry.namespace, NAMESPACE_APPLICATION_CONTROL)
                self.assertEqual(entry.kind, KIND_CONTROL)
                self.assertEqual(entry.profile_ids, (PROFILE_AMATEUR_JOINED,))
                self.assertEqual(len(entry.source_refs), 2)
                self.assertTrue(all(
                    source.verification_status == "confirmed"
                    for source in entry.source_refs
                ))

    def test_amateur_profile_inherits_legal_entries_and_adds_controls(self):
        legal = AMATEUR_WABUN_CATALOG.resolve(
            ".-", active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual([entry.value for entry in legal.filtered_candidates], ["イ"])

        for token, code in (("[ホレ]", "-..---"), ("[ラタ]", "...-.")):
            result = AMATEUR_WABUN_CATALOG.resolve(
                code,
                active_namespaces=(NAMESPACE_APPLICATION_CONTROL,),
                active_profile=PROFILE_AMATEUR_JOINED,
            )
            self.assertEqual([entry.value for entry in result.filtered_candidates], [token])

    def test_full_stop_is_a_profile_limited_reference_extension(self):
        from morse_wabun_legal import WABUN_LEGAL_CATALOG

        legal = WABUN_LEGAL_CATALOG.resolve(
            ".-.-.-", active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_JP_LEGAL,
        )
        self.assertEqual(
            [entry.value for entry in legal.filtered_candidates],
            ["、"],
        )

        extended = AMATEUR_WABUN_CATALOG.resolve(
            ".-.-.-", active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(
            [entry.value for entry in extended.filtered_candidates],
            ["、", "。"],
        )
        encoded = encode_wabun_text(
            "。", active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(encoded.code_sequence, (".-.-.-",))
        with self.assertRaises(UnsupportedWabunCharacter):
            encode_wabun_text("。", active_profile=PROFILE_JP_LEGAL)

    def test_legal_profile_does_not_expose_amateur_control_candidates(self):
        for token, code in (("[ホレ]", "-..---"), ("[ラタ]", "...-.")):
            result = AMATEUR_WABUN_CATALOG.resolve(
                code,
                active_namespaces=(NAMESPACE_APPLICATION_CONTROL,),
                active_profile=PROFILE_JP_LEGAL,
            )
            self.assertEqual(result.filtered_candidates, ())

    def test_bracketed_tokens_are_atomic_and_plain_kana_remain_text(self):
        result = normalize_wabun_text(
            "[ホレ]ホレ[ラタ]ラタ",
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(
            result.send_tokens,
            ("[ホレ]", "ホ", "レ", "[ラタ]", "ラ", "タ"),
        )
        self.assertEqual(
            result.source_spans,
            ((0, 4), (4, 5), (5, 6), (6, 10), (10, 11), (11, 12)),
        )

    def test_legal_profile_rejects_amateur_control_token(self):
        with self.assertRaises(UnsupportedWabunCharacter):
            normalize_wabun_text("[ホレ]")

    def test_amateur_encoder_uses_one_contiguous_code_per_control_token(self):
        encoded = encode_wabun_text(
            "カ[ホレ]ラ[ラタ]タ",
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(
            encoded.code_sequence,
            (".-..", "-..---", "...", "...-.", "-."),
        )
        self.assertEqual(
            encode_wabun_playback_sequence(
                "[ホレ][ラタ]",
                active_profile=PROFILE_AMATEUR_JOINED,
            ),
            "-..---" + LETTER_SEPARATOR + "...-.",
        )

    def test_bare_hore_and_rata_encode_as_ordinary_kana(self):
        encoded = encode_wabun_text(
            "ホレラタ",
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(encoded.code_sequence, ("-..", "---", "...", "-."))


class AmateurWabunReceiverCatalogTests(unittest.TestCase):
    def test_amateur_controls_are_available_as_separate_receive_candidates(self):
        catalog = build_receiver_catalog()
        for code, token in (("-..---", "[ホレ]"), ("...-.", "[ラタ]")):
            result = catalog.resolve(
                code,
                active_namespaces=(NAMESPACE_APPLICATION_CONTROL,),
                active_profile=PROFILE_AMATEUR_JOINED,
            )
            self.assertEqual(
                [(entry.value, entry.namespace) for entry in result.filtered_candidates],
                [(token, NAMESPACE_APPLICATION_CONTROL)],
            )

    def test_reference_full_stop_extension_is_an_additional_receive_candidate(self):
        catalog = build_receiver_catalog()
        result = catalog.resolve(
            ".-.-.-",
            active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(
            [entry.value for entry in result.filtered_candidates],
            ["、", "。"],
        )

    def test_legal_profile_filters_amateur_controls_from_receiver(self):
        catalog = build_receiver_catalog()
        result = catalog.resolve(
            "-..---",
            active_namespaces=(NAMESPACE_APPLICATION_CONTROL,),
            active_profile=PROFILE_JP_LEGAL,
        )
        self.assertEqual(result.filtered_candidates, ())


if __name__ == "__main__":
    unittest.main()
