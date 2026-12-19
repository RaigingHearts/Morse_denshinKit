"""End-to-end tests from the sender timing contract through PCM decoding."""

import unittest

from morse_common import encode_playback_sequence
from morse_decoder_codes import MORSE_CODE_DICT
from morse_decoder_core import MorseDecoderCore
from morse_signal import PcmSignalTracker
from morse_timing import build_playback_events


def iter_pcm_chunks(events, sample_rate, chunk_size):
    """Render sender events as simple PCM and yield fixed-size input chunks."""
    pending = []
    for kind, duration_ms in events:
        frame_count = int(round(sample_rate * duration_ms / 1000.0))
        sample = 0.2 if kind == "tone" else 0.0
        remaining = frame_count

        while remaining:
            available = chunk_size - len(pending)
            take = min(available, remaining)
            pending.extend([sample] * take)
            remaining -= take
            if len(pending) == chunk_size:
                yield pending
                pending = []

    if pending:
        pending.extend([0.0] * (chunk_size - len(pending)))
        yield pending


def decode_sender_text(text):
    sequence = encode_playback_sequence(text)
    events = build_playback_events(sequence)
    sample_rate = 44100
    chunk_size = 256
    tracker = PcmSignalTracker(sample_rate)
    decoder = MorseDecoderCore(MORSE_CODE_DICT)
    output = []

    for chunk in iter_pcm_chunks(events, sample_rate, chunk_size):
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

    def test_sender_timing_round_trips_single_character_and_word_boundary(self):
        self.assertEqual(decode_sender_text("E T"), "E T")


if __name__ == "__main__":
    unittest.main()
