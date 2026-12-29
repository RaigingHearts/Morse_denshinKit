import unittest

from morse_catalog import (
    KIND_CHARACTER, KIND_DAKUTEN, KIND_HANDAKUTEN,
    NAMESPACE_INTERNATIONAL, NAMESPACE_WABUN,
    PROFILE_AMATEUR_JOINED, PROFILE_JP_LEGAL,
    STATUS_AMBIGUOUS, STATUS_CONFIRMED, STATUS_UNKNOWN,
    MorseCatalog, MorseEntry, PhysicalDecodeTrace, SourceRef,
)


class MorseCatalogTests(unittest.TestCase):
    def setUp(self):
        self.entries = (
            MorseEntry("latin-a", ".-", "A", NAMESPACE_INTERNATIONAL, KIND_CHARACTER),
            MorseEntry("wabun-ka", ".-", "カ", NAMESPACE_WABUN, KIND_CHARACTER,
                       (PROFILE_JP_LEGAL, PROFILE_AMATEUR_JOINED)),
            MorseEntry("wabun-dakuten", "..", "゛", NAMESPACE_WABUN, KIND_DAKUTEN,
                       (PROFILE_JP_LEGAL, PROFILE_AMATEUR_JOINED)),
            MorseEntry("wabun-handakuten", "..--.", "゜", NAMESPACE_WABUN, KIND_HANDAKUTEN,
                       (PROFILE_JP_LEGAL,)),
            MorseEntry("regional-ka", ".-", "カ（地域候補）", NAMESPACE_WABUN,
                       KIND_CHARACTER, (PROFILE_AMATEUR_JOINED,), ("NIIGATA",)),
        )
        self.catalog = MorseCatalog(self.entries)

    def test_duplicate_codes_keep_all_candidates(self):
        result = self.catalog.resolve(".-")
        self.assertEqual(len(result.original_candidates), 3)
        self.assertEqual(len(result.filtered_candidates), 3)
        self.assertEqual(result.status, STATUS_AMBIGUOUS)

    def test_namespace_filter_does_not_destroy_original_candidates(self):
        result = self.catalog.resolve(".-", active_namespaces=(NAMESPACE_WABUN,))
        self.assertEqual(len(result.original_candidates), 3)
        self.assertEqual(len(result.filtered_candidates), 2)
        self.assertEqual(result.status, STATUS_AMBIGUOUS)

    def test_profile_and_state_filters_are_separate_from_original_candidates(self):
        result = self.catalog.resolve(
            ".-", active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_JP_LEGAL, active_state="NIIGATA",
        )
        self.assertEqual(len(result.original_candidates), 3)
        self.assertEqual([item.entry_id for item in result.filtered_candidates], ["wabun-ka"])
        self.assertEqual(result.status, STATUS_CONFIRMED)

    def test_amateur_profile_can_retain_regional_candidate(self):
        result = self.catalog.resolve(
            ".-", active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_AMATEUR_JOINED, active_state="NIIGATA",
        )
        self.assertEqual([item.entry_id for item in result.filtered_candidates],
                         ["wabun-ka", "regional-ka"])
        self.assertEqual(result.status, STATUS_AMBIGUOUS)

    def test_unknown_code_is_explicit(self):
        result = self.catalog.resolve("---..-")
        self.assertEqual(result.original_candidates, ())
        self.assertEqual(result.filtered_candidates, ())
        self.assertEqual(result.status, STATUS_UNKNOWN)

    def test_source_refs_are_multiple_and_do_not_rank_candidates(self):
        refs = (
            SourceRef("WABUN_DOC_A", "別表第一", "カの符号欄", "confirmed"),
            SourceRef("WABUN_DOC_B", "第2表", "カ行・カ", "unconfirmed"),
        )
        entry = MorseEntry("ka", ".-", "カ", NAMESPACE_WABUN,
                           KIND_CHARACTER, source_refs=refs)
        other = MorseEntry("a", ".-", "A", NAMESPACE_INTERNATIONAL, KIND_CHARACTER)
        result = MorseCatalog((other, entry)).resolve(".-")
        self.assertEqual(entry.source_refs, refs)
        self.assertEqual(result.status, STATUS_AMBIGUOUS)
        self.assertEqual([e.entry_id for e in result.filtered_candidates], ["a", "ka"])

    def test_physical_sequence_and_interpreted_text_are_separate(self):
        trace = self.catalog.trace(
            (".-", ".."), active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_JP_LEGAL,
        )
        self.assertIsInstance(trace, PhysicalDecodeTrace)
        self.assertEqual(trace.physical_code_sequence, (".-", ".."))
        self.assertIsNone(trace.interpreted_text)
        self.assertEqual(trace.resolutions[0].filtered_candidates[0].value, "カ")
        self.assertEqual(trace.resolutions[1].filtered_candidates[0].value, "゛")

    def test_unmatched_or_mark_only_sequence_is_not_synthesized(self):
        trace = self.catalog.trace(("..",), active_namespaces=(NAMESPACE_WABUN,),
                                   active_profile=PROFILE_JP_LEGAL)
        self.assertEqual(trace.physical_code_sequence, ("..",))
        self.assertIsNone(trace.interpreted_text)
        self.assertEqual(trace.resolutions[0].filtered_candidates[0].kind, KIND_DAKUTEN)

    def test_duplicate_entry_ids_are_rejected(self):
        entry = self.entries[0]
        with self.assertRaises(ValueError):
            MorseCatalog((entry, entry))

    def test_invalid_code_is_rejected(self):
        with self.assertRaises(ValueError):
            MorseEntry("bad", "x.-", "X", NAMESPACE_INTERNATIONAL, KIND_CHARACTER)
        with self.assertRaises(ValueError):
            self.catalog.resolve("x.-")

    def test_profile_without_restriction_is_universal(self):
        universal = MorseEntry("universal", "-.", "N", NAMESPACE_INTERNATIONAL, KIND_CHARACTER)
        self.assertEqual(MorseCatalog((universal,)).resolve("-.", active_profile=PROFILE_JP_LEGAL).status,
                         STATUS_CONFIRMED)

    def test_trace_rejects_misaligned_resolution(self):
        resolution = self.catalog.resolve(".-")
        with self.assertRaises(ValueError):
            PhysicalDecodeTrace(("..",), (resolution,))


if __name__ == "__main__":
    unittest.main()
