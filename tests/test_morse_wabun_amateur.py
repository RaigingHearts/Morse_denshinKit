import unittest

from morse_catalog import (
    KIND_CONTROL,
    NAMESPACE_APPLICATION_CONTROL,
    NAMESPACE_WABUN,
    PROFILE_AMATEUR_JOINED,
    PROFILE_AMATEUR_JOINED_EXTENDED,
    PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
    PROFILE_AMATEUR_WABUN,
)
from morse_decoder_catalog import build_receiver_catalog
from morse_wabun_amateur import AMATEUR_WABUN_CONTROL_ENTRIES, AMATEUR_WABUN_CATALOG
from morse_wabun_text import (
    UnsupportedWabunCharacter,
    encode_wabun_text,
    encode_wabun_playback_sequence,
    normalize_wabun_text,
)
from morse_timing import LETTER_SEPARATOR


class AmateurWabunControlCatalogTests(unittest.TestCase):
    def test_control_entries_have_exact_codes_and_source_provenance(self):
        expected = {
            "[ホレ]": (
                "-..---",
                (
                    "A1_CLUB_WABUN_OPERATION_CONVENTIONS",
                    "A1_CLUB_FAQ_HORE_RATA",
                    "MORSE_CODE_WORLD_INTERNATIONAL_MORSE2",
                    "WIKIPEDIA_PROSIGNS_FOR_MORSE_CODE",
                ),
                ("confirmed", "confirmed", "confirmed", "secondary-source"),
            ),
            "[ラタ]": (
                "...-.",
                ("A1_CLUB_WABUN_OPERATION_CONVENTIONS", "A1_CLUB_FAQ_HORE_RATA"),
                ("confirmed", "confirmed"),
            ),
        }
        self.assertEqual(len(AMATEUR_WABUN_CONTROL_ENTRIES), 2)
        for entry in AMATEUR_WABUN_CONTROL_ENTRIES:
            with self.subTest(value=entry.value):
                code, source_ids, verification_statuses = expected[entry.value]
                self.assertEqual(entry.code, code)
                self.assertEqual(entry.namespace, NAMESPACE_APPLICATION_CONTROL)
                self.assertEqual(entry.kind, KIND_CONTROL)
                self.assertEqual(
                    entry.profile_ids,
                    (PROFILE_AMATEUR_JOINED, PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC),
                )
                self.assertEqual(
                    tuple(source.source_id for source in entry.source_refs),
                    source_ids,
                )
                self.assertEqual(
                    tuple(source.verification_status for source in entry.source_refs),
                    verification_statuses,
                )

    def test_amateur_profile_uses_independent_wabun_entries_and_adds_controls(self):
        result = AMATEUR_WABUN_CATALOG.resolve(
            ".-", active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual([entry.value for entry in result.filtered_candidates], ["イ"])
        self.assertEqual(
            result.filtered_candidates[0].source_refs[0].source_id,
            "A1_CLUB_JAP_WABUN_TABLE",
        )

        for token, code in (("[ホレ]", "-..---"), ("[ラタ]", "...-.")):
            control = AMATEUR_WABUN_CATALOG.resolve(
                code, active_namespaces=(NAMESPACE_APPLICATION_CONTROL,),
                active_profile=PROFILE_AMATEUR_JOINED,
            )
            self.assertEqual([entry.value for entry in control.filtered_candidates], [token])

    def test_full_stop_is_an_explicit_amateur_reference_extension(self):
        base = AMATEUR_WABUN_CATALOG.resolve(
            ".-.-.-", active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(
            [entry.value for entry in base.filtered_candidates], ["、", "。"],
        )

        extended = AMATEUR_WABUN_CATALOG.resolve(
            ".-.-.-", active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_AMATEUR_JOINED_EXTENDED,
        )
        self.assertEqual(
            [entry.value for entry in extended.filtered_candidates], ["、", "。"],
        )
        for profile in (
            PROFILE_AMATEUR_JOINED,
            PROFILE_AMATEUR_JOINED_EXTENDED,
            PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
        ):
            encoded = encode_wabun_text("。", active_profile=profile)
            self.assertEqual(encoded.code_sequence, (".-.-.-",))
        for profile in (PROFILE_AMATEUR_WABUN,):
            with self.subTest(profile=profile):
                with self.assertRaises(UnsupportedWabunCharacter):
                    encode_wabun_text("。", active_profile=profile)

    def test_base_amateur_wabun_profile_does_not_expose_joined_controls(self):
        for token, code in (("[ホレ]", "-..---"), ("[ラタ]", "...-.")):
            result = AMATEUR_WABUN_CATALOG.resolve(
                code, active_namespaces=(NAMESPACE_APPLICATION_CONTROL,),
                active_profile=PROFILE_AMATEUR_WABUN,
            )
            self.assertEqual(result.filtered_candidates, ())

    def test_bracketed_tokens_are_atomic_and_plain_kana_remain_text(self):
        result = normalize_wabun_text(
            "[ホレ]ホレ[ラタ]ラタ", active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(
            result.send_tokens,
            ("[ホレ]", "ホ", "レ", "[ラタ]", "ラ", "タ"),
        )
        self.assertEqual(
            result.source_spans,
            ((0, 4), (4, 5), (5, 6), (6, 10), (10, 11), (11, 12)),
        )

    def test_base_amateur_wabun_profile_rejects_control_tokens(self):
        with self.assertRaises(UnsupportedWabunCharacter):
            normalize_wabun_text("[ホレ]", active_profile=PROFILE_AMATEUR_WABUN)

    def test_amateur_encoder_uses_one_contiguous_code_per_control_token(self):
        encoded = encode_wabun_text(
            "カ[ホレ]ラ[ラタ]タ", active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(
            encoded.code_sequence, (".-..", "-..---", "...", "...-.", "-."),
        )
        self.assertEqual(
            encode_wabun_playback_sequence(
                "[ホレ][ラタ]", active_profile=PROFILE_AMATEUR_JOINED,
            ),
            "-..---" + LETTER_SEPARATOR + "...-.",
        )

    def test_bare_hore_and_rata_encode_as_ordinary_kana(self):
        encoded = encode_wabun_text("ホレラタ", active_profile=PROFILE_AMATEUR_JOINED)
        self.assertEqual(encoded.code_sequence, ("-..", "---", "...", "-."))


class AmateurWabunReceiverCatalogTests(unittest.TestCase):
    def test_amateur_controls_are_available_as_separate_receive_candidates(self):
        catalog = build_receiver_catalog()
        for code, token in (("-..---", "[ホレ]"), ("...-.", "[ラタ]")):
            result = catalog.resolve(
                code, active_namespaces=(NAMESPACE_APPLICATION_CONTROL,),
                active_profile=PROFILE_AMATEUR_JOINED,
            )
            self.assertEqual(
                [(entry.value, entry.namespace) for entry in result.filtered_candidates],
                [(token, NAMESPACE_APPLICATION_CONTROL)],
            )

    def test_reference_full_stop_is_a_receive_candidate_in_joined_profiles(self):
        catalog = build_receiver_catalog()
        base = catalog.resolve(
            ".-.-.-", active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(
            [entry.value for entry in base.filtered_candidates], ["、", "。"],
        )

        extended = catalog.resolve(
            ".-.-.-", active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_AMATEUR_JOINED_EXTENDED,
        )
        self.assertEqual(
            [entry.value for entry in extended.filtered_candidates], ["、", "。"],
        )
        period = next(
            entry for entry in base.filtered_candidates if entry.value == "。"
        )
        self.assertEqual(period.source_refs[0].verification_status, "unverified")
        numeric = catalog.resolve(
            ".-.-.-", active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
        )
        self.assertTrue(any(entry.value == "。" for entry in numeric.filtered_candidates))

    def test_receiver_catalog_excludes_archival_legal_entries(self):
        catalog = build_receiver_catalog()
        self.assertFalse(any(
            entry.source_refs and
            entry.source_refs[0].source_id == "JP_RADIO_OPERATION_RULES_325M50080000017"
            for entry in catalog.entries
        ))


if __name__ == "__main__":
    unittest.main()
