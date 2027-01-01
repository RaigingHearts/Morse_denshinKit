"""End-to-end tests from the sender timing contract through PCM decoding."""

import math
import unittest

from morse_common import encode_playback_sequence
from morse_composite_mode import encode_composite_playback_sequence
from morse_decoder_codes import MORSE_CODE_DICT, PROSIGN_DECODE_DICT
from morse_decoder_core import MorseDecoderCore
from morse_signal import AdaptiveSignalDetector, PcmSignalTracker
from morse_timing import LETTER_SEPARATOR, build_playback_events


def iter_pcm_chunks(events, sample_rate, chunk_size, amplitude=0.2):
    """Render sender events as a continuous-phase sine wave and fixed chunks."""
    pending = []
    frequency = 882
    phase = 0.0
    phase_step = 2.0 * math.pi * frequency / sample_rate

    for kind, duration_ms in events:
        frame_count = int(round(sample_rate * duration_ms / 1000.0))
        if kind == "tone":
            samples = [
                amplitude * math.sin(phase + phase_step * index)
                for index in range(frame_count)
            ]
        else:
            samples = [0.0] * frame_count

        # The sender oscillator phase continues advancing during silence.
        phase = (phase + phase_step * frame_count) % (2.0 * math.pi)

        offset = 0
        while offset < frame_count:
            available = chunk_size - len(pending)
            take = min(available, frame_count - offset)
            pending.extend(samples[offset:offset + take])
            offset += take
            if len(pending) == chunk_size:
                yield pending
                pending = []

    if pending:
        pending.extend([0.0] * (chunk_size - len(pending)))
        yield pending


def decode_sender_text(text, adaptive=False, amplitude=0.2):
    sequence = encode_playback_sequence(text)
    events = build_playback_events(sequence)
    sample_rate = 44100
    chunk_size = 256
    detector = (
        AdaptiveSignalDetector(
            sample_rate=sample_rate,
            calibration_duration_ms=100,
        )
        if adaptive else None
    )
    tracker = PcmSignalTracker(sample_rate, detector=detector)
    decoder = MorseDecoderCore(
        MORSE_CODE_DICT,
        prosign_code_dict=PROSIGN_DECODE_DICT,
    )
    output = []

    for chunk in iter_pcm_chunks(events, sample_rate, chunk_size, amplitude):
        transition = tracker.process_chunk(chunk)
        if transition is None:
            continue

        previous_state, duration_samples = transition
        duration = duration_samples / float(sample_rate)
        if previous_state == PcmSignalTracker.SILENCE:
            decoded, _ = decoder.process_silence_gap(duration)
            if decoded:
                output.append(decoded)
        else:
            decoder.process_sound_element(duration)

    if tracker.state == PcmSignalTracker.SOUND:
        decoder.process_sound_element(
            tracker.elapsed_samples() / float(sample_rate)
        )

    final_character = decoder.flush()
    if final_character:
        output.append(final_character)
    return "".join(output)


class SenderToReceiverPcmIntegrationTests(unittest.TestCase):
    def test_sender_timing_round_trips_multiword_callsign_message(self):
        message = "CQ CQ CQ DE HFBDKSM PSE K"
        self.assertEqual(decode_sender_text(message), message)

    def test_sender_timing_round_trips_full_alphabet_and_digits(self):
        message = "ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789"
        self.assertEqual(decode_sender_text(message), message)

    def test_sender_timing_round_trips_supported_punctuation(self):
        message = "SOS, TEST? 42/7-OK."
        self.assertEqual(decode_sender_text(message), message)

    def test_sender_timing_round_trips_line_break_as_aa_prosign(self):
        message = "CQ CQ\nPSE K"
        self.assertEqual(decode_sender_text(message), message)

    def test_sender_timing_round_trips_consecutive_line_breaks(self):
        message = "A\n\nT"
        self.assertEqual(decode_sender_text(message), message)

    def test_sender_timing_round_trips_leading_and_trailing_line_breaks(self):
        for message in ("\nA", "A\n"):
            with self.subTest(message=message):
                self.assertEqual(decode_sender_text(message), message)

    def test_sender_timing_keeps_separated_a_characters_distinct_from_aa(self):
        message = "A A"
        self.assertEqual(decode_sender_text(message), message)

    def test_sender_timing_round_trips_single_character_and_word_boundary(self):
        self.assertEqual(decode_sender_text("E T"), "E T")

    def test_adaptive_detection_round_trips_full_message_at_reduced_amplitude(self):
        message = "CQ CQ CQ DE HFBDKSM PSE K"
        self.assertEqual(
            decode_sender_text(message, adaptive=True, amplitude=0.04),
            message,
        )

    def test_adaptive_detection_round_trips_multiline_message(self):
        message = "CQ CQ\nPSE K"
        self.assertEqual(
            decode_sender_text(message, adaptive=True, amplitude=0.08),
            message,
        )


def decode_wabun_sender_candidates(text, amplitude=0.2):
    """Decode Wabun sender PCM into lossless candidate fragments."""
    from morse_catalog import (
        NAMESPACE_PROSIGN,
        NAMESPACE_RECEIVER_ONLY,
        NAMESPACE_WABUN,
        PROFILE_AMATEUR_JOINED,
    )
    from morse_decoder_catalog import build_receiver_catalog
    from morse_wabun_text import encode_wabun_playback_sequence

    sample_rate = 44100
    chunk_size = 256
    sequence = encode_wabun_playback_sequence(text)
    events = build_playback_events(sequence)
    tracker = PcmSignalTracker(sample_rate)
    decoder = MorseDecoderCore(
        catalog=build_receiver_catalog(),
        active_namespaces=(
            NAMESPACE_WABUN,
            NAMESPACE_PROSIGN,
            NAMESPACE_RECEIVER_ONLY,
        ),
        active_profile=PROFILE_AMATEUR_JOINED,
    )
    fragments = []

    for chunk in iter_pcm_chunks(events, sample_rate, chunk_size, amplitude):
        transition = tracker.process_chunk(chunk)
        if transition is None:
            continue
        previous_state, duration_samples = transition
        duration = duration_samples / float(sample_rate)
        if previous_state == PcmSignalTracker.SILENCE:
            fragment, _ = decoder.process_silence_gap_candidates(duration)
            if fragment is not None:
                fragments.append(fragment)
        else:
            decoder.process_sound_element(duration)

    if tracker.state == PcmSignalTracker.SOUND:
        decoder.process_sound_element(
            tracker.elapsed_samples() / float(sample_rate)
        )

    final_fragment = decoder.flush_candidates()
    if final_fragment is not None:
        fragments.append(final_fragment)
    return fragments


def decode_composite_sender_codes(text, amplitude=0.2):
    """Decode composite-telegraphy sender PCM while retaining physical code candidates."""
    from morse_decoder_catalog import build_receiver_catalog

    sample_rate = 44100
    chunk_size = 256
    sequence = encode_composite_playback_sequence(text)
    events = build_playback_events(sequence)
    tracker = PcmSignalTracker(sample_rate)
    decoder = MorseDecoderCore(catalog=build_receiver_catalog())
    fragments = []

    for chunk in iter_pcm_chunks(events, sample_rate, chunk_size, amplitude):
        transition = tracker.process_chunk(chunk)
        if transition is None:
            continue
        previous_state, duration_samples = transition
        duration = duration_samples / float(sample_rate)
        if previous_state == PcmSignalTracker.SILENCE:
            fragment, _ = decoder.process_silence_gap_candidates(duration)
            if fragment is not None:
                fragments.append(fragment)
        else:
            decoder.process_sound_element(duration)

    if tracker.state == PcmSignalTracker.SOUND:
        decoder.process_sound_element(
            tracker.elapsed_samples() / float(sample_rate)
        )

    final_fragment = decoder.flush_candidates()
    if final_fragment is not None:
        fragments.append(final_fragment)
    return sequence, fragments


# Backward-compatible helper alias for historical test utilities.
decode_mixed_sender_codes = decode_composite_sender_codes


class CompositeTelegraphySenderToReceiverPcmIntegrationTests(unittest.TestCase):
    def test_composite_telegraphy_tokens_survive_timing_and_synthetic_pcm(self):
        sequence, fragments = decode_composite_sender_codes(
            "A[ホレ]カ[ラタ]B"
        )
        expected_codes = (".-", "-..---", ".-..", "...-.", "-...")
        self.assertEqual(sequence.split(LETTER_SEPARATOR), list(expected_codes))
        self.assertEqual(
            tuple(fragment.resolution.raw_code for fragment in fragments),
            expected_codes,
        )


class WabunSenderToReceiverPcmIntegrationTests(unittest.TestCase):
    def test_wabun_voiced_text_round_trips_as_independent_physical_tokens(self):
        fragments = decode_wabun_sender_candidates("ガパ")

        self.assertEqual(
            tuple(fragment.resolution.raw_code for fragment in fragments),
            (".-..", "..", "-...", "..--."),
        )
        self.assertEqual(
            tuple(
                fragment.resolution.filtered_candidates[0].value
                for fragment in fragments
            ),
            ("カ", "゛", "ハ", "゜"),
        )

    def test_wabun_parenthesis_collision_remains_ambiguous_after_pcm_decode(self):
        from morse_catalog import STATUS_AMBIGUOUS

        fragments = decode_wabun_sender_candidates("ル")

        self.assertEqual(len(fragments), 1)
        resolution = fragments[0].resolution
        self.assertEqual(resolution.raw_code, "-.--.")
        self.assertEqual(resolution.status, STATUS_AMBIGUOUS)
        self.assertEqual(
            tuple(entry.value for entry in resolution.filtered_candidates),
            ("(", "KN（連続送信：指定局のみ応答）", "ル"),
        )



if __name__ == "__main__":
    unittest.main()
