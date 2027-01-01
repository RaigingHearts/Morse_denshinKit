"""Tests for preserving incomplete receiver input without confirming it."""

import queue
import unittest

from morse_decoder_catalog import (
    INTERNATIONAL_RECEIVE_NAMESPACES,
    build_receiver_catalog,
)
from morse_decoder_core import MorseDecoderCore
from morse_decoader.main import (
    MorseDecoderApp,
    _CANDIDATE_MESSAGE,
    flush_incomplete_receive_fragment,
)
from morse_signal import PcmSignalTracker


class InterruptedReceiveFlushTests(unittest.TestCase):
    def make_decoder(self):
        return MorseDecoderCore(
            catalog=build_receiver_catalog(),
            active_namespaces=INTERNATIONAL_RECEIVE_NAMESPACES,
        )

    def test_interrupted_tone_is_included_in_final_candidate(self):
        decoder = self.make_decoder()
        tracker = PcmSignalTracker(sample_rate=1000)
        tracker.process_chunk([0.0] * 10)
        tracker.process_chunk([0.1] * 80)

        fragment = flush_incomplete_receive_fragment(decoder, tracker, 1000)

        self.assertIsNotNone(fragment)
        self.assertEqual(fragment.boundary, "FINAL")
        self.assertEqual(fragment.resolution.raw_code, ".")
        self.assertEqual(decoder.current_sequence, "")

    def test_pending_code_during_silence_is_flushed(self):
        decoder = self.make_decoder()
        decoder.process_sound_element(0.08)
        tracker = PcmSignalTracker(sample_rate=1000)

        fragment = flush_incomplete_receive_fragment(decoder, tracker, 1000)

        self.assertIsNotNone(fragment)
        self.assertEqual(fragment.resolution.raw_code, ".")
        self.assertEqual(fragment.boundary, "FINAL")

    def test_interrupted_hore_does_not_switch_receive_mode(self):
        from morse_decoder_catalog import AMATEUR_WABUN_RECEIVE_NAMESPACES
        from morse_catalog import PROFILE_AMATEUR_JOINED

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
        tracker = PcmSignalTracker(sample_rate=1000)

        fragment = flush_incomplete_receive_fragment(decoder, tracker, 1000)

        self.assertEqual(fragment.resolution.raw_code, "-..---")
        self.assertEqual(fragment.boundary, "FINAL")
        self.assertIsNone(fragment.mode_transition)
        self.assertEqual(
            decoder.active_namespaces, INTERNATIONAL_RECEIVE_NAMESPACES
        )
        self.assertIsNone(decoder.active_profile)

    def test_stream_end_path_queues_interrupted_fragment_as_uncertain(self):
        app = MorseDecoderApp.__new__(MorseDecoderApp)
        app.decoder_core = self.make_decoder()
        app.output_queue = queue.Queue()
        tracker = PcmSignalTracker(sample_rate=1000)
        tracker.process_chunk([0.0] * 10)
        tracker.process_chunk([0.1] * 80)

        fragment = app._queue_incomplete_receive_fragment(tracker)

        self.assertEqual(fragment.resolution.raw_code, ".")
        message = app.output_queue.get_nowait()
        self.assertIs(message[0], _CANDIDATE_MESSAGE)
        self.assertEqual(message[1], fragment)
        self.assertTrue(message[2])

    def test_overflow_path_queues_interrupted_fragment_as_uncertain(self):
        app = MorseDecoderApp.__new__(MorseDecoderApp)
        app.decoder_core = self.make_decoder()
        app.output_queue = queue.Queue()
        app.decoder_core.process_sound_element(0.08)
        tracker = PcmSignalTracker(sample_rate=1000)

        app._handle_input_overflow(tracker)

        message = app.output_queue.get_nowait()
        self.assertIs(message[0], _CANDIDATE_MESSAGE)
        self.assertEqual(message[1].resolution.raw_code, ".")
        self.assertTrue(message[2])
        self.assertIn("オーバーフロー", app.output_queue.get_nowait())


if __name__ == "__main__":
    unittest.main()
