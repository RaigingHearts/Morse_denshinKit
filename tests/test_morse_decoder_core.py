"""Tests for the hardware-independent Morse decoder state machine."""

import unittest

from morse_catalog import (
    KIND_CHARACTER,
    NAMESPACE_INTERNATIONAL,
    PROFILE_AMATEUR_JOINED,
    PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
    MorseCatalog,
    MorseEntry,
)
from morse_decoder_catalog import (
    AMATEUR_WABUN_ABBREVIATED_NUMERIC_RECEIVE_NAMESPACES,
    AMATEUR_WABUN_RECEIVE_NAMESPACES,
    INTERNATIONAL_RECEIVE_NAMESPACES,
    build_receiver_catalog,
)
from morse_decoder_core import (
    CandidateFragment,
    MorseDecoderCore,
    ReceiveSessionState,
    RECEIVE_EVENT_PARTIAL_SEQUENCE,
    RECEIVE_EVENT_HORE_AMBIGUOUS,
    RECEIVE_EVENT_HORE_CONFIRMED,
    RECEIVE_EVENT_HORE_UNCERTAIN,
    RECEIVE_EVENT_RATA_AUTO_RETURN,
    RECEIVE_EVENT_RATA_OBSERVED,
    RECEIVE_EVENT_RATA_WITHOUT_CONFIRMED_HORE,
)


MORSE = {
    "E": ".",
    "T": "-",
    "I": "..",
    "A": ".-",
    "S": "...",
}


class MorseDecoderCoreTests(unittest.TestCase):
    def make_decoder(self, **kwargs):
        return MorseDecoderCore(MORSE, **kwargs)

    def test_short_tone_appends_dit(self):
        decoder = self.make_decoder()
        self.assertFalse(decoder.process_sound_element(0.08))
        self.assertEqual(decoder.current_sequence, ".")

    def test_long_tone_appends_dah(self):
        decoder = self.make_decoder()
        self.assertFalse(decoder.process_sound_element(0.17))
        self.assertEqual(decoder.current_sequence, "-")

    def test_very_short_tone_is_ignored(self):
        decoder = self.make_decoder()
        self.assertFalse(decoder.process_sound_element(0.009))
        self.assertEqual(decoder.current_sequence, "")

    def test_character_gap_decodes_and_clears_sequence(self):
        decoder = self.make_decoder()
        decoder.process_sound_element(0.08)
        decoded, timing_changed = decoder.process_silence_gap(0.16)
        self.assertEqual(decoded, "E")
        self.assertFalse(timing_changed)
        self.assertEqual(decoder.current_sequence, "")

    def test_word_gap_decodes_and_appends_space(self):
        decoder = self.make_decoder()
        decoder.process_sound_element(0.08)
        decoded, timing_changed = decoder.process_silence_gap(0.40)
        self.assertEqual(decoded, "E ")
        self.assertFalse(timing_changed)
        self.assertEqual(decoder.current_sequence, "")

    def test_intra_character_gap_keeps_sequence_and_records_duration(self):
        decoder = self.make_decoder()
        decoder.process_sound_element(0.08)
        decoded, timing_changed = decoder.process_silence_gap(0.08)
        self.assertIsNone(decoded)
        self.assertFalse(timing_changed)
        self.assertEqual(decoder.current_sequence, ".")
        self.assertEqual(list(decoder.recent_intra_char_gap_durations), [0.08])

    def test_aa_prosign_decodes_as_line_break(self):
        decoder = self.make_decoder(prosign_code_dict={".-.-": "\n"})
        for duration in (0.08, 0.17, 0.08, 0.17):
            decoder.process_sound_element(duration)
        decoded, timing_changed = decoder.process_silence_gap(0.16)
        self.assertEqual(decoded, "\n")
        self.assertFalse(timing_changed)
        self.assertEqual(decoder.current_sequence, "")

    def test_aa_prosign_does_not_gain_trailing_word_space(self):
        decoder = self.make_decoder(prosign_code_dict={".-.-": "\n"})
        for duration in (0.08, 0.17, 0.08, 0.17):
            decoder.process_sound_element(duration)
        decoded, timing_changed = decoder.process_silence_gap(0.40)
        self.assertEqual(decoded, "\n")
        self.assertFalse(timing_changed)

    def test_aa_prosign_is_decoded_by_final_flush(self):
        decoder = self.make_decoder(prosign_code_dict={".-.-": "\n"})
        for duration in (0.08, 0.17, 0.08, 0.17):
            decoder.process_sound_element(duration)
        self.assertEqual(decoder.flush(), "\n")
        self.assertIsNone(decoder.flush())

    def test_unknown_sequence_is_preserved_in_visible_fallback(self):
        decoder = self.make_decoder()
        for _ in range(4):
            decoder.process_sound_element(0.17)
        decoded, _ = decoder.process_silence_gap(0.16)
        self.assertEqual(decoded, "[----]?")

    def test_flush_decodes_final_character_once(self):
        decoder = self.make_decoder()
        decoder.process_sound_element(0.08)
        self.assertEqual(decoder.flush(), "E")
        self.assertIsNone(decoder.flush())
        self.assertEqual(decoder.current_sequence, "")

    def test_reset_restores_initial_timing_and_clears_history(self):
        decoder = self.make_decoder()
        decoder.process_sound_element(0.08)
        decoder.process_silence_gap(0.08)
        decoder.dit_duration = 0.12
        decoder.reset()
        self.assertEqual(decoder.current_sequence, "")
        self.assertEqual(decoder.dit_duration, 0.08)
        self.assertEqual(list(decoder.recent_dit_durations), [])
        self.assertEqual(list(decoder.recent_intra_char_gap_durations), [])

    def test_duration_validation_rejects_invalid_values(self):
        decoder = self.make_decoder()
        for value in (True, "0.1"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    decoder.process_sound_element(value)
        for value in (-0.1, float("nan"), float("inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    decoder.process_silence_gap(value)


    def test_default_history_updates_after_eight_samples(self):
        decoder = self.make_decoder()
        for index in range(7):
            self.assertFalse(decoder.process_sound_element(0.06 + index * 0.001))
        self.assertTrue(decoder.process_sound_element(0.067))

    def test_adaptive_timing_uses_validated_history_and_clamps(self):
        decoder = self.make_decoder(history_size=4)
        decoder.recent_dit_durations.extend([0.06, 0.08])
        decoder.recent_intra_char_gap_durations.extend([0.07, 0.09])
        self.assertTrue(decoder.update_adaptive_timing())
        self.assertAlmostEqual(decoder.dit_duration, 0.075)

        decoder.recent_dit_durations.clear()
        decoder.recent_intra_char_gap_durations.clear()
        decoder.recent_dit_durations.extend([0.001, 0.9])
        self.assertFalse(decoder.update_adaptive_timing())
        self.assertAlmostEqual(decoder.dit_duration, 0.075)


    def test_confirmed_hore_switches_international_receiver_to_joined_wabun(self):
        decoder = MorseDecoderCore(
            catalog=build_receiver_catalog(),
            active_namespaces=INTERNATIONAL_RECEIVE_NAMESPACES,
            mode_transitions={
                "amateur-wabun:control:hore": (
                    AMATEUR_WABUN_RECEIVE_NAMESPACES,
                    PROFILE_AMATEUR_JOINED,
                    "和文（アマチュア連接）",
                ),
            },
        )

        for mark in "-..---":
            decoder.process_sound_element(0.17 if mark == "-" else 0.08)
        fragment, timing_changed = decoder.process_silence_gap_candidates(0.16)

        self.assertFalse(timing_changed)
        self.assertEqual(len(fragment.resolution.filtered_candidates), 1)
        self.assertEqual(
            fragment.resolution.filtered_candidates[0].entry_id,
            "amateur-wabun:control:hore",
        )
        self.assertEqual(fragment.mode_transition, "和文（アマチュア連接）")
        self.assertEqual(decoder.active_namespaces, AMATEUR_WABUN_RECEIVE_NAMESPACES)
        self.assertEqual(decoder.active_profile, PROFILE_AMATEUR_JOINED)

        for mark in ".-.-":
            decoder.process_sound_element(0.17 if mark == "-" else 0.08)
        kana_fragment, _ = decoder.process_silence_gap_candidates(0.16)
        self.assertTrue(any(
            entry.value == "ロ"
            for entry in kana_fragment.resolution.filtered_candidates
        ))

        # RATA is deliberately not configured as an automatic return signal.
        for mark in "...-.":
            decoder.process_sound_element(0.17 if mark == "-" else 0.08)
        rata_fragment, _ = decoder.process_silence_gap_candidates(0.16)
        self.assertIsNone(rata_fragment.mode_transition)
        self.assertEqual(decoder.active_namespaces, AMATEUR_WABUN_RECEIVE_NAMESPACES)
        self.assertEqual(decoder.active_profile, PROFILE_AMATEUR_JOINED)

    def test_idle_timeout_flush_after_hore_keeps_wabun_receive_mode(self):
        decoder = MorseDecoderCore(
            catalog=build_receiver_catalog(),
            active_namespaces=INTERNATIONAL_RECEIVE_NAMESPACES,
            mode_transitions={
                "amateur-wabun:control:hore": (
                    AMATEUR_WABUN_RECEIVE_NAMESPACES,
                    PROFILE_AMATEUR_JOINED,
                    "和文（アマチュア連接）",
                ),
            },
        )

        for mark in "-..---":
            decoder.process_sound_element(0.17 if mark == "-" else 0.08)
        hore_fragment, _ = decoder.process_silence_gap_candidates(0.16)

        self.assertEqual(hore_fragment.mode_transition, "和文（アマチュア連接）")
        self.assertEqual(decoder.active_namespaces, AMATEUR_WABUN_RECEIVE_NAMESPACES)
        self.assertEqual(decoder.active_profile, PROFILE_AMATEUR_JOINED)

        # Simulate the pending character being flushed by the receiver's idle timeout.
        decoder.process_sound_element(0.08)
        idle_fragment = decoder.flush_candidates()

        self.assertEqual(idle_fragment.boundary, "FINAL")
        self.assertIsNone(idle_fragment.mode_transition)
        self.assertEqual(decoder.active_namespaces, AMATEUR_WABUN_RECEIVE_NAMESPACES)
        self.assertEqual(decoder.active_profile, PROFILE_AMATEUR_JOINED)

    def test_ambiguous_hore_candidate_does_not_switch_receive_mode(self):
        base_catalog = build_receiver_catalog()
        catalog = MorseCatalog(
            base_catalog.entries + (
                MorseEntry(
                    "test:ambiguous-hore-code",
                    "-..---",
                    "TEST",
                    NAMESPACE_INTERNATIONAL,
                    KIND_CHARACTER,
                ),
            )
        )
        decoder = MorseDecoderCore(
            catalog=catalog,
            active_namespaces=INTERNATIONAL_RECEIVE_NAMESPACES,
            mode_transitions={
                "amateur-wabun:control:hore": (
                    AMATEUR_WABUN_RECEIVE_NAMESPACES,
                    PROFILE_AMATEUR_JOINED,
                    "和文（アマチュア連接）",
                ),
            },
        )

        for mark in "-..---":
            decoder.process_sound_element(0.17 if mark == "-" else 0.08)
        fragment, _ = decoder.process_silence_gap_candidates(0.16)

        self.assertEqual(fragment.resolution.status, "AMBIGUOUS")
        self.assertIsNone(fragment.mode_transition)
        self.assertEqual(decoder.active_namespaces, INTERNATIONAL_RECEIVE_NAMESPACES)
        self.assertIsNone(decoder.active_profile)

    def test_hore_does_not_override_explicit_abbreviated_numeric_profile(self):
        decoder = MorseDecoderCore(
            catalog=build_receiver_catalog(),
            active_namespaces=AMATEUR_WABUN_ABBREVIATED_NUMERIC_RECEIVE_NAMESPACES,
            active_profile=PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
            mode_transitions={
                "amateur-wabun:control:hore": (
                    AMATEUR_WABUN_RECEIVE_NAMESPACES,
                    PROFILE_AMATEUR_JOINED,
                    "和文（アマチュア連接）",
                ),
            },
        )

        for mark in "-..---":
            decoder.process_sound_element(0.17 if mark == "-" else 0.08)
        fragment, _ = decoder.process_silence_gap_candidates(0.16)

        self.assertIsNone(fragment.mode_transition)
        self.assertEqual(
            decoder.active_namespaces,
            AMATEUR_WABUN_ABBREVIATED_NUMERIC_RECEIVE_NAMESPACES,
        )
        self.assertEqual(
            decoder.active_profile,
            PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
        )

    def test_uncertain_flush_does_not_trigger_hore_mode_transition(self):
        decoder = MorseDecoderCore(
            catalog=build_receiver_catalog(),
            active_namespaces=INTERNATIONAL_RECEIVE_NAMESPACES,
            mode_transitions={
                "amateur-wabun:control:hore": (
                    AMATEUR_WABUN_RECEIVE_NAMESPACES,
                    PROFILE_AMATEUR_JOINED,
                    "和文（アマチュア連接）",
                ),
            },
        )
        for mark in "-..---":
            decoder.process_sound_element(0.17 if mark == "-" else 0.08)

        fragment = decoder.flush_candidates()

        self.assertEqual(fragment.boundary, "FINAL")
        self.assertIsNone(fragment.mode_transition)
        self.assertEqual(decoder.active_namespaces, INTERNATIONAL_RECEIVE_NAMESPACES)
        self.assertIsNone(decoder.active_profile)


class ReceiveSessionStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_receiver_catalog()

    def make_fragment(self, code, boundary="CHARACTER", mode_transition=None):
        resolution = self.catalog.resolve(
            code,
            active_namespaces=(
                "INTERNATIONAL", "APPLICATION_CONTROL", "PROSIGN",
                "PROCEDURAL_SIGNAL", "INTERNATIONAL_EXTENSION", "WABUN",
                "AMATEUR_NUMERIC",
            ),
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        return CandidateFragment(resolution, boundary, mode_transition)

    def test_confirmed_hore_opens_wabun_interval(self):
        session = ReceiveSessionState()
        event = session.record(self.make_fragment("-..---"))
        self.assertEqual(event.event_type, RECEIVE_EVENT_HORE_CONFIRMED)
        self.assertTrue(session.wabun_interval_open)

    def test_ambiguous_hore_is_recorded_without_opening_interval(self):
        base = self.catalog
        ambiguous = MorseCatalog(base.entries + (
            MorseEntry(
                "test:ambiguous-hore",
                "-..---",
                "TEST",
                NAMESPACE_INTERNATIONAL,
                KIND_CHARACTER,
            ),
        ))
        resolution = ambiguous.resolve(
            "-..---",
            active_namespaces=(
                "INTERNATIONAL", "APPLICATION_CONTROL", "PROSIGN",
                "PROCEDURAL_SIGNAL", "INTERNATIONAL_EXTENSION", "WABUN",
                "AMATEUR_NUMERIC",
            ),
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        session = ReceiveSessionState()
        event = session.record(CandidateFragment(resolution, "CHARACTER"))
        self.assertEqual(event.event_type, RECEIVE_EVENT_HORE_AMBIGUOUS)
        self.assertFalse(session.wabun_interval_open)

    def test_uncertain_hore_is_recorded_without_opening_interval(self):
        session = ReceiveSessionState()
        event = session.record(self.make_fragment("-..---", "FINAL"), uncertain=True)
        self.assertEqual(event.event_type, RECEIVE_EVENT_HORE_UNCERTAIN)
        self.assertFalse(session.wabun_interval_open)

    def test_confirmed_rata_transition_closes_wabun_interval_automatically(self):
        session = ReceiveSessionState()
        session.record(self.make_fragment("-..---"))
        event = session.record(
            self.make_fragment("...-.", mode_transition="欧文")
        )
        self.assertEqual(event.event_type, RECEIVE_EVENT_RATA_AUTO_RETURN)
        self.assertFalse(session.wabun_interval_open)
        self.assertEqual(session.wabun_interval_end_reason, "rata")

    def test_rata_without_applied_mode_transition_remains_an_observation(self):
        session = ReceiveSessionState()
        session.record(self.make_fragment("-..---"))
        event = session.record(self.make_fragment("...-."))
        self.assertEqual(event.event_type, RECEIVE_EVENT_RATA_OBSERVED)
        self.assertTrue(session.wabun_interval_open)

    def test_rata_without_confirmed_hore_is_only_an_observation(self):
        session = ReceiveSessionState()
        event = session.record(self.make_fragment("...-."))
        self.assertEqual(event.event_type, RECEIVE_EVENT_RATA_WITHOUT_CONFIRMED_HORE)
        self.assertFalse(session.wabun_interval_open)

    def test_uncertain_partial_code_records_possible_control_prefixes(self):
        session = ReceiveSessionState()
        event = session.record(
            self.make_fragment("-..--", "FINAL"), uncertain=True
        )
        self.assertEqual(event.event_type, RECEIVE_EVENT_PARTIAL_SEQUENCE)
        self.assertEqual(event.raw_code, "-..--")
        self.assertEqual(event.possible_control_tokens, ("[ホレ]",))
        self.assertFalse(session.wabun_interval_open)

    def test_valid_wabun_character_prefix_is_not_mislabeled_as_partial_control(self):
        session = ReceiveSessionState()
        event = session.record(self.make_fragment("-..--", "CHARACTER"))
        self.assertEqual(event.event_type, "CONFIRMED")
        self.assertEqual(event.possible_control_tokens, ("[ホレ]",))

    def test_reset_clears_session_history_and_interval(self):
        session = ReceiveSessionState()
        session.record(self.make_fragment("-..---"))
        session.record(self.make_fragment("...-."))
        session.reset()
        self.assertEqual(session.events, [])
        self.assertFalse(session.wabun_interval_open)


if __name__ == "__main__":
    unittest.main()
