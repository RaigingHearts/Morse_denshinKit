"""Synthetic PCM-to-Morse integration tests without an audio device."""

import unittest

from morse_decoder_core import MorseDecoderCore
from morse_signal import PcmSignalTracker


class PcmToMorseIntegrationTests(unittest.TestCase):
    def test_synthetic_a_pattern_decodes_from_pcm_chunks(self):
        sample_rate = 1000
        tracker = PcmSignalTracker(sample_rate=sample_rate, threshold=0.1)
        decoder = MorseDecoderCore({"A": ".-"})

        chunks = (
            [0.0] * 10,   # initial silence
            [0.2] * 80,   # dit
            [0.0] * 60,   # intra-character gap
            [0.2] * 180,  # dah
            [0.0] * 10,   # final silence; stop will flush the character
        )

        for chunk in chunks:
            transition = tracker.process_chunk(chunk)
            if transition is None:
                continue

            previous_state, duration_samples = transition
            duration = duration_samples / float(sample_rate)
            if previous_state == PcmSignalTracker.SILENCE:
                decoder.process_silence_gap(duration)
            else:
                decoder.process_sound_element(duration)

        self.assertEqual(decoder.flush(), "A")
        self.assertIsNone(decoder.flush())

    def test_sample_position_is_independent_of_chunk_processing_delay(self):
        tracker = PcmSignalTracker(sample_rate=1000, threshold=0.1)
        tracker.process_chunk([0.0] * 100)
        tracker.process_chunk([0.2] * 100)
        tracker.process_chunk([0.0] * 100)

        self.assertEqual(tracker.sample_position, 300)
        self.assertEqual(tracker.elapsed_samples(), 100)


if __name__ == "__main__":
    unittest.main()
