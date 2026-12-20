"""Hardware-independent Morse signal decoding state machine."""

import math
from collections import deque
from statistics import mean


INITIAL_DIT_DURATION = 0.08
MIN_DIT_DURATION = 0.020
MAX_DIT_DURATION = 0.200
ADAPTIVE_HISTORY_SIZE = 15

DASH_FACTOR_MIN = 2.0
INTER_CHAR_GAP_FACTOR_MIN = 2.0
WORD_GAP_FACTOR_MIN = 5.0
INTRA_CHAR_GAP_FACTOR_MAX = 1.8


class MorseDecoderCore:
    """Convert measured tone/silence durations into decoded text fragments."""

    def __init__(
        self,
        morse_code_dict,
        initial_dit_duration=INITIAL_DIT_DURATION,
        min_dit_duration=MIN_DIT_DURATION,
        max_dit_duration=MAX_DIT_DURATION,
        history_size=ADAPTIVE_HISTORY_SIZE,
        prosign_code_dict=None,
    ):
        self.reverse_code = {value: key for key, value in morse_code_dict.items()}
        self.reverse_prosign = dict(prosign_code_dict or {})
        self.initial_dit_duration = initial_dit_duration
        self.min_dit_duration = min_dit_duration
        self.max_dit_duration = max_dit_duration
        self.history_size = history_size
        self._history_threshold = max(1, int(math.ceil(history_size / 2.0)))
        self.recent_dit_durations = deque(maxlen=history_size)
        self.recent_intra_char_gap_durations = deque(maxlen=history_size)
        self.reset()

    def reset(self):
        """Clear the current character and timing history."""
        self.current_sequence = ""
        self.dit_duration = self.initial_dit_duration
        self.recent_dit_durations.clear()
        self.recent_intra_char_gap_durations.clear()

    def _validate_duration(self, duration):
        if isinstance(duration, bool) or not isinstance(duration, (int, float)):
            raise TypeError("duration must be a number")
        if not math.isfinite(duration) or duration < 0:
            raise ValueError("duration must be finite and non-negative")

    def _decode_current_sequence(self):
        if self.current_sequence in self.reverse_prosign:
            return self.reverse_prosign[self.current_sequence]
        return self.reverse_code.get(
            self.current_sequence,
            "[{}]?".format(self.current_sequence),
        )

    def update_adaptive_timing(self):
        """Update dit duration from bounded short-tone and intra-gap history."""
        valid_dits = [
            duration for duration in self.recent_dit_durations
            if self.min_dit_duration < duration < self.max_dit_duration
        ]
        valid_gaps = [
            duration for duration in self.recent_intra_char_gap_durations
            if self.min_dit_duration / 2 < duration < self.max_dit_duration * 1.5
        ]

        if not valid_dits and not valid_gaps:
            return False

        estimated_dit = self.dit_duration
        if valid_dits:
            estimated_dit = mean(valid_dits)
        if valid_gaps:
            gap_estimate = mean(valid_gaps)
            if valid_dits:
                estimated_dit = (estimated_dit + gap_estimate) / 2.0
            else:
                estimated_dit = gap_estimate

        self.dit_duration = min(
            max(estimated_dit, self.min_dit_duration),
            self.max_dit_duration,
        )
        return True

    def process_sound_element(self, duration):
        """Append a dit/dah mark; return whether adaptive timing changed."""
        self._validate_duration(duration)
        if duration < self.min_dit_duration / 2.0:
            return False

        if duration > self.dit_duration * DASH_FACTOR_MIN:
            self.current_sequence += "-"
            return False

        self.current_sequence += "."
        self.recent_dit_durations.append(duration)
        if len(self.recent_dit_durations) >= self._history_threshold:
            return self.update_adaptive_timing()
        return False

    def process_silence_gap(self, duration):
        """Return decoded text at a character/word boundary, otherwise None.

        The second return value indicates that adaptive timing changed.
        """
        self._validate_duration(duration)
        if duration < self.min_dit_duration / 3.0 or not self.current_sequence:
            return None, False

        if duration >= self.dit_duration * WORD_GAP_FACTOR_MIN:
            decoded = self._decode_current_sequence()
            self.current_sequence = ""
            # A line-ending prosign already carries its own boundary. Do not
            # append a word-space after it.
            if decoded != "\n":
                decoded += " "
            return decoded, False

        if duration >= self.dit_duration * INTER_CHAR_GAP_FACTOR_MIN:
            decoded = self._decode_current_sequence()
            self.current_sequence = ""
            return decoded, False

        if duration > self.min_dit_duration / 2.0:
            self.recent_intra_char_gap_durations.append(duration)
            if len(self.recent_intra_char_gap_durations) >= self._history_threshold:
                return None, self.update_adaptive_timing()

        return None, False

    def flush(self):
        """Decode and clear a final partial character, if one is pending."""
        if not self.current_sequence:
            return None
        decoded = self._decode_current_sequence()
        self.current_sequence = ""
        return decoded
