import unittest

from morse_catalog import (
    NAMESPACE_RECEIVER_ONLY,
    NAMESPACE_WABUN,
    PROFILE_AMATEUR_JOINED,
    STATUS_AMBIGUOUS,
    STATUS_CONFIRMED,
)
from morse_decoder_catalog import build_receiver_catalog


class ReceiverCatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog = build_receiver_catalog()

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


if __name__ == "__main__":
    unittest.main()
