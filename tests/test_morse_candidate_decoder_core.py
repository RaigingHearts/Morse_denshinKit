import unittest

from morse_catalog import (
    KIND_CHARACTER, NAMESPACE_INTERNATIONAL, NAMESPACE_RECEIVER_ONLY,
    NAMESPACE_WABUN, PROFILE_AMATEUR_WABUN, STATUS_AMBIGUOUS, STATUS_CONFIRMED,
    STATUS_UNKNOWN, MorseCatalog, MorseEntry,
)
from morse_common import MORSE_CODE
from morse_decoder_codes import RECEIVER_ONLY_MAPPINGS
from morse_wabun_legal import WABUN_LEGAL_ENTRIES
from morse_decoder_core import CandidateFragment, MorseDecoderCore


class MorseCandidateDecoderCoreTests(unittest.TestCase):
    def setUp(self):
        # Synthetic fixtures exercise collisions; these are not production code assignments.
        self.catalog = MorseCatalog((
            MorseEntry("latin-a", ".-", "A", NAMESPACE_INTERNATIONAL, KIND_CHARACTER),
            MorseEntry("wabun-ka", ".-", "カ", NAMESPACE_WABUN, KIND_CHARACTER,
                       (PROFILE_JP_LEGAL,)),
            MorseEntry("wabun-ka-alt", ".-", "カ（別候補）", NAMESPACE_WABUN,
                       KIND_CHARACTER, (PROFILE_JP_LEGAL,)),
        ))

    def feed_dot_dash(self, decoder):
        decoder.process_sound_element(0.08)
        decoder.process_sound_element(0.17)

    def test_character_boundary_returns_all_candidates(self):
        decoder = MorseDecoderCore(
            catalog=self.catalog,
            active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_JP_LEGAL,
        )
        self.feed_dot_dash(decoder)
        fragment, timing_changed = decoder.process_silence_gap_candidates(0.16)

        self.assertIsInstance(fragment, CandidateFragment)
        self.assertFalse(timing_changed)
        self.assertEqual(fragment.boundary, "CHARACTER")
        self.assertEqual(fragment.resolution.raw_code, ".-")
        self.assertEqual(len(fragment.resolution.original_candidates), 3)
        self.assertEqual(len(fragment.resolution.filtered_candidates), 2)
        self.assertEqual(fragment.resolution.status, STATUS_AMBIGUOUS)

    def test_word_boundary_is_reported_separately_not_appended_to_text(self):
        decoder = MorseDecoderCore(catalog=self.catalog)
        self.feed_dot_dash(decoder)
        fragment, timing_changed = decoder.process_silence_gap_candidates(0.40)

        self.assertFalse(timing_changed)
        self.assertEqual(fragment.boundary, "WORD")
        self.assertEqual(fragment.resolution.raw_code, ".-")

    def test_final_flush_returns_candidate_resolution(self):
        decoder = MorseDecoderCore(catalog=self.catalog)
        self.feed_dot_dash(decoder)
        fragment = decoder.flush_candidates()

        self.assertEqual(fragment.boundary, "FINAL")
        self.assertEqual(fragment.resolution.status, STATUS_AMBIGUOUS)
        self.assertIsNone(decoder.flush_candidates())

    def test_unknown_code_remains_explicit(self):
        decoder = MorseDecoderCore(catalog=self.catalog)
        for duration in (0.17, 0.17, 0.17, 0.17):
            decoder.process_sound_element(duration)
        fragment, _ = decoder.process_silence_gap_candidates(0.16)

        self.assertEqual(fragment.resolution.status, STATUS_UNKNOWN)
        self.assertEqual(fragment.resolution.original_candidates, ())

    def test_legal_wabun_table_flows_through_timing_core_and_keeps_latin_candidate(self):
        international = tuple(
            MorseEntry("int:{}".format(value), code, value,
                       NAMESPACE_INTERNATIONAL, KIND_CHARACTER)
            for value, code in MORSE_CODE.items()
        )
        receiver_only = tuple(
            MorseEntry("rx:{}".format(value), code, value,
                       NAMESPACE_RECEIVER_ONLY, KIND_CHARACTER)
            for value, code in RECEIVER_ONLY_MAPPINGS.items()
        )
        catalog = MorseCatalog(international + receiver_only + WABUN_LEGAL_ENTRIES)
        decoder = MorseDecoderCore(
            catalog=catalog,
            active_namespaces=(NAMESPACE_WABUN,),
            active_profile=PROFILE_JP_LEGAL,
        )
        self.feed_dot_dash(decoder)
        fragment, _ = decoder.process_silence_gap_candidates(0.16)

        self.assertEqual(fragment.resolution.status, STATUS_CONFIRMED)
        self.assertEqual(
            tuple(item.value for item in fragment.resolution.original_candidates),
            ("A", "イ"),
        )
        self.assertEqual(
            tuple(item.value for item in fragment.resolution.filtered_candidates),
            ("イ",),
        )

    def test_legal_wabun_and_receiver_symbol_collision_stays_ambiguous(self):
        international = tuple(
            MorseEntry("int:{}".format(value), code, value,
                       NAMESPACE_INTERNATIONAL, KIND_CHARACTER)
            for value, code in MORSE_CODE.items()
        )
        receiver_only = tuple(
            MorseEntry("rx:{}".format(value), code, value,
                       NAMESPACE_RECEIVER_ONLY, KIND_CHARACTER)
            for value, code in RECEIVER_ONLY_MAPPINGS.items()
        )
        catalog = MorseCatalog(international + receiver_only + WABUN_LEGAL_ENTRIES)
        decoder = MorseDecoderCore(catalog=catalog)
        for duration in (0.17, 0.08, 0.08, 0.08, 0.17):
            decoder.process_sound_element(duration)
        fragment, _ = decoder.process_silence_gap_candidates(0.16)

        self.assertEqual(fragment.resolution.status, STATUS_AMBIGUOUS)
        self.assertEqual(
            tuple(item.value for item in fragment.resolution.filtered_candidates),
            ("=", "メ", "＝"),
        )

    def test_candidate_methods_require_catalog(self):
        decoder = MorseDecoderCore({"E": "."})
        with self.assertRaises(RuntimeError):
            decoder.process_silence_gap_candidates(0.16)
        with self.assertRaises(RuntimeError):
            decoder.flush_candidates()

    def test_decoder_requires_legacy_mapping_or_catalog(self):
        with self.assertRaises(TypeError):
            MorseDecoderCore()


if __name__ == "__main__":
    unittest.main()
