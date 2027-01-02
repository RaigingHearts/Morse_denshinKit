"""Hardware-independent Morse signal decoding state machine."""

import math
from collections import deque
from dataclasses import dataclass
from statistics import mean

from morse_catalog import CandidateResolution, MorseCatalog


INITIAL_DIT_DURATION = 0.08
MIN_DIT_DURATION = 0.020
MAX_DIT_DURATION = 0.200
ADAPTIVE_HISTORY_SIZE = 15

DASH_FACTOR_MIN = 2.0
INTER_CHAR_GAP_FACTOR_MIN = 2.0
WORD_GAP_FACTOR_MIN = 5.0
INTRA_CHAR_GAP_FACTOR_MAX = 1.8


RECEIVE_EVENT_HORE_CONFIRMED = "HORE_CONFIRMED"
RECEIVE_EVENT_HORE_AMBIGUOUS = "HORE_AMBIGUOUS"
RECEIVE_EVENT_HORE_UNCERTAIN = "HORE_UNCERTAIN"
RECEIVE_EVENT_RATA_OBSERVED = "RATA_OBSERVED"
RECEIVE_EVENT_RATA_AUTO_RETURN = "RATA_AUTO_RETURN"
RECEIVE_EVENT_RATA_WITHOUT_CONFIRMED_HORE = "RATA_WITHOUT_CONFIRMED_HORE"
RECEIVE_EVENT_PARTIAL_SEQUENCE = "PARTIAL_SEQUENCE"
RECEIVE_EVENT_UNKNOWN_CODE = "UNKNOWN_CODE"
RECEIVE_EVENT_AMBIGUOUS = "AMBIGUOUS"
RECEIVE_EVENT_CONFIRMED = "CONFIRMED"
RECEIVE_EVENT_UNCERTAIN = "UNCERTAIN"


@dataclass(frozen=True)
class ReceiveSessionEvent:
    """A session-level observation; it never changes the active receive mode."""

    event_type: str
    raw_code: str
    boundary: str
    uncertain: bool = False
    possible_control_tokens: tuple = ()


class CompositeReceiveSessionState:
    """Track composite-telegraphy intervals independently of candidate choice.

    A RATA control candidate may end the active Wabun interval while its
    physical-code meaning remains ambiguous. The candidate set is never
    modified or prioritized by this session tracker.
    """

    HORE_ENTRY_ID = "amateur-wabun:control:hore"
    RATA_ENTRY_ID = "amateur-wabun:control:rata"
    CONTROL_CODES = (("[ホレ]", "-..---"), ("[ラタ]", "...-."))

    def __init__(self):
        self.events = []
        self.wabun_interval_open = False
        self.wabun_interval_started = False
        self.wabun_interval_end_reason = None

    def reset(self):
        self.events[:] = []
        self.wabun_interval_open = False
        self.wabun_interval_started = False
        self.wabun_interval_end_reason = None

    def close_wabun_interval(self, reason):
        """Close the interval and retain the signal-derived return reason."""
        self.wabun_interval_open = False
        self.wabun_interval_end_reason = reason

    @classmethod
    def _matching_control_prefixes(cls, code):
        """Return possible control tokens, without asserting their intent."""
        return tuple(
            token for token, control_code in cls.CONTROL_CODES
            if len(code) < len(control_code) and control_code.startswith(code)
        )

    def record(self, fragment, uncertain=False):
        """Record one resolved fragment and return its event classification."""
        resolution = fragment.resolution
        entries = resolution.filtered_candidates
        entry_ids = {entry.entry_id for entry in entries}
        code = resolution.raw_code
        possible_control_tokens = self._matching_control_prefixes(code)

        if uncertain:
            if possible_control_tokens:
                event_type = RECEIVE_EVENT_PARTIAL_SEQUENCE
            elif self.HORE_ENTRY_ID in entry_ids:
                event_type = RECEIVE_EVENT_HORE_UNCERTAIN
            else:
                event_type = RECEIVE_EVENT_UNCERTAIN
        elif self.HORE_ENTRY_ID in entry_ids:
            event_type = (
                RECEIVE_EVENT_HORE_CONFIRMED
                if resolution.status == "CONFIRMED"
                else RECEIVE_EVENT_HORE_AMBIGUOUS
            )
            if event_type == RECEIVE_EVENT_HORE_CONFIRMED:
                self.wabun_interval_open = True
                self.wabun_interval_started = True
                self.wabun_interval_end_reason = None
        elif self.RATA_ENTRY_ID in entry_ids:
            if self.wabun_interval_open and fragment.mode_transition == "欧文":
                event_type = RECEIVE_EVENT_RATA_AUTO_RETURN
                self.close_wabun_interval(reason="rata")
            else:
                event_type = (
                    RECEIVE_EVENT_RATA_OBSERVED
                    if self.wabun_interval_open
                    else RECEIVE_EVENT_RATA_WITHOUT_CONFIRMED_HORE
                )
        elif resolution.status == "UNKNOWN":
            event_type = RECEIVE_EVENT_UNKNOWN_CODE
        elif resolution.status == "AMBIGUOUS":
            event_type = RECEIVE_EVENT_AMBIGUOUS
        else:
            event_type = RECEIVE_EVENT_CONFIRMED

        event = ReceiveSessionEvent(
            event_type=event_type,
            raw_code=code,
            boundary=fragment.boundary,
            uncertain=bool(uncertain),
            possible_control_tokens=possible_control_tokens,
        )
        self.events.append(event)
        return event


# Backward-compatible name retained for existing receiver integrations.
ReceiveSessionState = CompositeReceiveSessionState


@dataclass(frozen=True)
class CandidateFragment:
    """One decoded physical code with an explicit boundary type."""

    resolution: CandidateResolution
    boundary: str
    mode_transition: str = None


class MorseDecoderCore:
    """Convert measured tone/silence durations into decoded text fragments."""

    def __init__(
        self,
        morse_code_dict=None,
        initial_dit_duration=INITIAL_DIT_DURATION,
        min_dit_duration=MIN_DIT_DURATION,
        max_dit_duration=MAX_DIT_DURATION,
        history_size=ADAPTIVE_HISTORY_SIZE,
        prosign_code_dict=None,
        catalog=None,
        active_namespaces=None,
        active_profile=None,
        active_state=None,
        mode_transitions=None,
    ):
        if catalog is not None and not isinstance(catalog, MorseCatalog):
            raise TypeError("catalog must be a MorseCatalog or None")
        if morse_code_dict is None and catalog is None:
            raise TypeError("morse_code_dict or catalog is required")
        self.catalog = catalog
        self.active_namespaces = active_namespaces
        self.active_profile = active_profile
        self.active_state = active_state
        self.mode_transitions = dict(mode_transitions or {})
        self.reverse_code = {
            value: key for key, value in (morse_code_dict or {}).items()
        }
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
        """Clear the current character, timing history, and signal-derived interval."""
        self.current_sequence = ""
        self.dit_duration = self.initial_dit_duration
        self.recent_dit_durations.clear()
        self.recent_intra_char_gap_durations.clear()
        # A manually selected Wabun profile is not evidence of a HORE-opened
        # composite interval. Only a confirmed HORE transition opens this gate.
        self._wabun_interval_open = False

    def _validate_duration(self, duration):
        if isinstance(duration, bool) or not isinstance(duration, (int, float)):
            raise TypeError("duration must be a number")
        if not math.isfinite(duration) or duration < 0:
            raise ValueError("duration must be finite and non-negative")

    def _decode_sequence(self, sequence):
        if sequence in self.reverse_prosign:
            return self.reverse_prosign[sequence]
        return self.reverse_code.get(
            sequence,
            "[{}]?".format(sequence),
        )

    def _decode_current_sequence(self):
        return self._decode_sequence(self.current_sequence)

    def _consume_silence_gap(self, duration):
        """Return (sequence, boundary, timing_changed) for one silence gap."""
        self._validate_duration(duration)
        if duration < self.min_dit_duration / 3.0 or not self.current_sequence:
            return None, None, False

        if duration >= self.dit_duration * WORD_GAP_FACTOR_MIN:
            sequence = self.current_sequence
            self.current_sequence = ""
            return sequence, "WORD", False

        if duration >= self.dit_duration * INTER_CHAR_GAP_FACTOR_MIN:
            sequence = self.current_sequence
            self.current_sequence = ""
            return sequence, "CHARACTER", False

        if duration > self.min_dit_duration / 2.0:
            self.recent_intra_char_gap_durations.append(duration)
            if len(self.recent_intra_char_gap_durations) >= self._history_threshold:
                return None, None, self.update_adaptive_timing()

        return None, None, False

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
        """Return legacy decoded text at a character/word boundary."""
        sequence, boundary, timing_changed = self._consume_silence_gap(duration)
        if sequence is None:
            return None, timing_changed
        decoded = self._decode_sequence(sequence)
        # A line-ending prosign already carries its own boundary.
        if boundary == "WORD" and decoded != "\n":
            decoded += " "
        return decoded, timing_changed

    def _resolve_candidate_fragment(self, sequence, boundary, allow_mode_transition=True):
        """Resolve one code, then apply only an explicitly configured transition."""
        resolution = self.catalog.resolve(
            sequence,
            active_namespaces=self.active_namespaces,
            active_profile=self.active_profile,
            active_state=self.active_state,
        )
        mode_transition = None
        transition_candidates = [
            entry for entry in resolution.filtered_candidates
            if entry.entry_id in self.mode_transitions
        ]
        # Candidate interpretation and state transitions are separate, but
        # ambiguous transitions are opt-in per control. HORE remains strict:
        # an ambiguous HORE code must not switch modes. RATA may opt in while
        # the receiver is inside its confirmed Wabun profile.
        if allow_mode_transition and len(transition_candidates) == 1:
            candidate = transition_candidates[0]
            transition = self.mode_transitions[candidate.entry_id]
            allowed_source_profiles = transition[3] if len(transition) > 3 else None
            allow_ambiguous = bool(transition[4]) if len(transition) > 4 else False
            transition_is_eligible = (
                self.active_profile in allowed_source_profiles
                if allowed_source_profiles is not None
                else self.active_profile is None
            )
            transition_is_unambiguous = (
                len(resolution.filtered_candidates) == 1 or allow_ambiguous
            )
            # RATA may share its physical code with another meaning, but
            # it can end only an interval opened by a confirmed HORE signal.
            # Merely selecting a Wabun profile manually is not sufficient.
            if candidate.entry_id == CompositeReceiveSessionState.RATA_ENTRY_ID:
                transition_is_eligible = (
                    transition_is_eligible and self._wabun_interval_open
                )
            if transition_is_eligible and transition_is_unambiguous:
                namespaces, profile, mode_label = transition[:3]
                self.active_namespaces = tuple(namespaces)
                self.active_profile = profile
                mode_transition = mode_label
                if candidate.entry_id == CompositeReceiveSessionState.HORE_ENTRY_ID:
                    self._wabun_interval_open = True
                elif candidate.entry_id == CompositeReceiveSessionState.RATA_ENTRY_ID:
                    self._wabun_interval_open = False
        return CandidateFragment(resolution, boundary, mode_transition)

    def process_silence_gap_candidates(self, duration):
        """Return a CandidateFragment without flattening or prioritizing candidates."""
        if self.catalog is None:
            raise RuntimeError("candidate decoding requires a MorseCatalog")
        sequence, boundary, timing_changed = self._consume_silence_gap(duration)
        if sequence is None:
            return None, timing_changed
        return self._resolve_candidate_fragment(sequence, boundary), timing_changed

    def flush_candidates(self):
        """Resolve the final physical code without synthesizing interpreted text."""
        if self.catalog is None:
            raise RuntimeError("candidate decoding requires a MorseCatalog")
        if not self.current_sequence:
            return None
        sequence = self.current_sequence
        self.current_sequence = ""
        # A flush may follow an audio overflow and is therefore not sufficient
        # evidence to change the receiver's interpretation mode.
        return self._resolve_candidate_fragment(
            sequence, "FINAL", allow_mode_transition=False
        )

    def flush(self):
        """Decode and clear a final partial character, if one is pending."""
        if not self.current_sequence:
            return None
        decoded = self._decode_current_sequence()
        self.current_sequence = ""
        return decoded
