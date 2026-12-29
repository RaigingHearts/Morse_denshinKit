import unittest

from morse_catalog import (
    KIND_CHARACTER, NAMESPACE_INTERNATIONAL, NAMESPACE_WABUN,
    PROFILE_JP_LEGAL, STATUS_AMBIGUOUS, STATUS_UNKNOWN,
    MorseCatalog, MorseEntry,
)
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
