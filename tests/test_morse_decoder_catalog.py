import unittest

from morse_catalog import (
    NAMESPACE_RECEIVER_ONLY,
    NAMESPACE_PROSIGN,
    NAMESPACE_PROCEDURAL_SIGNAL,
    NAMESPACE_INTERNATIONAL,
    NAMESPACE_WABUN,
    PROFILE_AMATEUR_JOINED,
    STATUS_AMBIGUOUS,
    STATUS_CONFIRMED,
)
from morse_decoder_catalog import (
    INTERNATIONAL_RECEIVE_NAMESPACES,
    AMATEUR_WABUN_RECEIVE_NAMESPACES,
    build_receiver_catalog,
    RECEIVER_ONLY_MAPPINGS,
)


class ReceiverCatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog = build_receiver_catalog()

    def test_receiver_only_punctuation_has_itu_source_provenance(self):
        for value, code in RECEIVER_ONLY_MAPPINGS.items():
            with self.subTest(value=value):
                candidates = self.catalog.resolve(code).original_candidates
                entry = next(
                    item for item in candidates
                    if item.namespace == NAMESPACE_RECEIVER_ONLY
                    and item.value == value
                )
                self.assertTrue(entry.source_refs)
                self.assertTrue(any(
                    ref.source_id == "ITU_R_M1677_1"
                    and ref.verification_status == "confirmed"
                    for ref in entry.source_refs
                ))

    def test_amateur_wabun_and_legacy_parenthesis_are_both_visible(self):
        result = self.catalog.resolve(
            "-.--.",
            active_namespaces=(
                NAMESPACE_WABUN,
                NAMESPACE_RECEIVER_ONLY,
            ),
            active_profile=PROFILE_AMATEUR_JOINED,
        )

        self.assertEqual(result.status, STATUS_AMBIGUOUS)
        self.assertEqual(
            {(entry.value, entry.namespace) for entry in result.filtered_candidates},
            {("ル", NAMESPACE_WABUN), ("(", NAMESPACE_RECEIVER_ONLY)},
        )

    def test_opening_parenthesis_collision_is_not_collapsed(self):
        result = self.catalog.resolve(
            "-.--.-",
            active_namespaces=(
                NAMESPACE_WABUN,
                NAMESPACE_RECEIVER_ONLY,
            ),
            active_profile=PROFILE_AMATEUR_JOINED,
        )

        self.assertEqual(result.status, STATUS_AMBIGUOUS)
        self.assertEqual(
            {(entry.value, entry.namespace) for entry in result.filtered_candidates},
            {("（", NAMESPACE_WABUN), (")", NAMESPACE_RECEIVER_ONLY)},
        )

    def test_closing_parenthesis_collides_with_international_quotation_marks(self):
        result = self.catalog.resolve(
            ".-..-.",
            active_namespaces=(
                NAMESPACE_WABUN,
                NAMESPACE_RECEIVER_ONLY,
            ),
            active_profile=PROFILE_AMATEUR_JOINED,
        )

        self.assertEqual(result.status, STATUS_AMBIGUOUS)
        candidates = {
            entry.value: entry for entry in result.filtered_candidates
        }
        self.assertEqual(set(candidates), {"）", "“”"})
        quote = candidates["“”"]
        self.assertEqual(quote.namespace, NAMESPACE_RECEIVER_ONLY)
        self.assertEqual(len(quote.source_refs), 1)
        self.assertEqual(quote.source_refs[0].source_id, "ITU_R_M1677_1")
        self.assertIn("1.1.3", quote.source_refs[0].table)

    def test_international_mode_filters_wabun_but_keeps_original_candidates(self):
        result = self.catalog.resolve(
            "-.--.",
            active_namespaces=(NAMESPACE_RECEIVER_ONLY,),
        )

        self.assertEqual(result.status, STATUS_CONFIRMED)
        self.assertEqual(
            tuple(entry.value for entry in result.original_candidates),
            ("(", "ル"),
        )
        self.assertEqual(
            tuple(entry.value for entry in result.filtered_candidates),
            ("(",),
        )

    def test_international_mode_keeps_itu_quotation_marks(self):
        result = self.catalog.resolve(
            ".-..-.",
            active_namespaces=(NAMESPACE_RECEIVER_ONLY,),
        )

        self.assertEqual(result.status, STATUS_CONFIRMED)
        self.assertEqual(
            {entry.value for entry in result.original_candidates},
            {"）", "“”"},
        )
        self.assertEqual(
            {entry.value for entry in result.filtered_candidates},
            {"“”"},
        )

    def test_k_signal_remains_ambiguous_with_letter_k(self):
        self.assertIn(NAMESPACE_PROCEDURAL_SIGNAL, INTERNATIONAL_RECEIVE_NAMESPACES)
        self.assertIn(NAMESPACE_PROCEDURAL_SIGNAL, AMATEUR_WABUN_RECEIVE_NAMESPACES)
        result = self.catalog.resolve(
            "-.-",
            active_namespaces=(NAMESPACE_INTERNATIONAL, NAMESPACE_PROCEDURAL_SIGNAL),
        )
        self.assertEqual(result.status, STATUS_AMBIGUOUS)
        self.assertEqual(
            {entry.value for entry in result.filtered_candidates},
            {"K", "[K]（送信要求）"},
        )
        signal = next(
            entry for entry in result.filtered_candidates
            if entry.namespace == NAMESPACE_PROCEDURAL_SIGNAL
        )
        self.assertEqual(len(signal.source_refs), 2)

    def test_ar_signal_remains_ambiguous_with_plus(self):
        result = self.catalog.resolve(
            ".-.-.",
            active_namespaces=(NAMESPACE_RECEIVER_ONLY, NAMESPACE_PROSIGN),
        )
        self.assertEqual(result.status, STATUS_AMBIGUOUS)
        self.assertEqual(
            {entry.value for entry in result.filtered_candidates},
            {"+", "[AR]（メッセージ終了）"},
        )
        ar = next(entry for entry in result.filtered_candidates if entry.value.startswith("[AR]"))
        self.assertEqual(len(ar.source_refs), 2)

    def test_hh_is_an_eight_dit_receiver_control_candidate(self):
        result = self.catalog.resolve(
            "........", active_namespaces=(NAMESPACE_PROSIGN,)
        )
        self.assertEqual(result.status, STATUS_CONFIRMED)
        self.assertEqual(
            tuple(entry.value for entry in result.filtered_candidates),
            ("[HH]（訂正）",),
        )
        self.assertEqual(len(result.filtered_candidates[0].source_refs), 2)

    def test_bt_is_received_as_equals_not_as_a_second_bt_candidate(self):
        result = self.catalog.resolve(
            "-...-", active_namespaces=(NAMESPACE_RECEIVER_ONLY, NAMESPACE_PROSIGN)
        )
        self.assertEqual(
            {entry.value for entry in result.filtered_candidates}, {"="}
        )
        self.assertEqual(len(result.filtered_candidates[0].source_refs), 2)


if __name__ == "__main__":
    unittest.main()
