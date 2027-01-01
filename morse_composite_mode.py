"""Canonical sender-side International/Wabun composite-telegraphy encoder.

This parser composes the existing International and Wabun code systems. It does
not infer mode from character content and does not change receiver behavior.
"""

from morse_common import (
    AA_PROSIGN,
    LINE_END_MARKER,
    UnsupportedMorseCharacter,
    encode_text,
)
from morse_catalog import (
    PROFILE_AMATEUR_JOINED,
    PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
)
from morse_timing import LETTER_SEPARATOR
from morse_wabun_text import (
    AmbiguousWabunCharacter,
    UnsupportedWabunCharacter,
    encode_wabun_text,
)


INTERNATIONAL = "INTERNATIONAL"
WABUN = "WABUN"

# Longest token first so the purpose-qualified RATA form is never split.
CONTROL_TOKENS = (
    "[ラタ:訂正]",
    "[ホレ]",
    "[ラタ]",
    "[DO]",
    "[NJ]",
)


class CompositeInputError(ValueError):
    """Invalid control transition or text for the active composite-telegraphy segment."""

    def __init__(self, message, index, token=None):
        self.index = index
        self.token = token
        super().__init__(
            "Composite telegraphy input at index {}: {}".format(index, message)
        )


def _find_next_control(text, start):
    matches = []
    for token in CONTROL_TOKENS:
        position = text.find(token, start)
        if position >= 0:
            matches.append((position, token))
    if not matches:
        return None, None
    return min(matches, key=lambda item: (item[0], -len(item[1])))


def _encode_segment(segment, state, active_wabun_profile, source_offset):
    if not segment:
        return []
    try:
        if state == INTERNATIONAL:
            return encode_text(segment)
        return list(
            encode_wabun_text(
                segment, active_profile=active_wabun_profile
            ).code_sequence
        )
    except (
        UnsupportedMorseCharacter,
        UnsupportedWabunCharacter,
        AmbiguousWabunCharacter,
    ) as error:
        local_index = getattr(error, "index", 0)
        raise CompositeInputError(
            str(error), source_offset + local_index
        ) from error


def _append_segment(
    patterns,
    segment,
    state,
    active_wabun_profile,
    source_offset,
    followed_by_control,
):
    """Append one mode-specific text segment while retaining word boundaries."""
    if not segment:
        return

    horizontal = " \t\v\f"
    leading_count = len(segment) - len(segment.lstrip(horizontal))
    trailing_count = len(segment) - len(segment.rstrip(horizontal))
    end = len(segment) - trailing_count if trailing_count else len(segment)
    core = segment[leading_count:end]

    if not core:
        # Whitespace between two control tokens is still a word boundary.
        if patterns and followed_by_control and segment:
            if patterns[-1] != LINE_END_MARKER:
                patterns.append(" ")
        return

    if (
        leading_count
        and patterns
        and not core.startswith(("\r", "\n"))
        and patterns[-1] != LINE_END_MARKER
    ):
        patterns.append(" ")

    patterns.extend(
        _encode_segment(
            core,
            state,
            active_wabun_profile,
            source_offset + leading_count,
        )
    )

    if (
        trailing_count
        and followed_by_control
        and patterns
        and patterns[-1] != LINE_END_MARKER
    ):
        patterns.append(" ")


def _control_pattern(token, active_wabun_profile):
    canonical = "[ホレ]" if token in ("[ホレ]", "[DO]", "[NJ]") else "[ラタ]"
    return encode_wabun_text(
        canonical, active_profile=active_wabun_profile
    ).code_sequence


def _patterns_to_playback_sequence(patterns):
    sequence = []
    previous_was_token = False

    for pattern in patterns:
        if pattern == " ":
            if sequence and sequence[-1] != " ":
                sequence.append(" ")
            previous_was_token = False
            continue

        if previous_was_token:
            sequence.append(LETTER_SEPARATOR)

        if pattern == LINE_END_MARKER:
            sequence.append(AA_PROSIGN)
        else:
            sequence.append(pattern)
        previous_was_token = True

    return "".join(sequence)


def encode_composite_playback_sequence(
    text, active_wabun_profile=PROFILE_AMATEUR_JOINED
):
    """Encode a message whose explicit controls combine International/Wabun code systems.

    Each message starts in International mode. [ホレ] enters Wabun;
    [ラタ] emits the same physical RATA signal and returns to International;
    [ラタ:訂正] emits that signal but keeps the Wabun state. The state is
    local to this call and is never inferred by the receiver.
    """
    if not isinstance(text, str):
        raise TypeError("text must be str")
    if active_wabun_profile not in (
        PROFILE_AMATEUR_JOINED,
        PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
    ):
        raise ValueError(
            "unsupported Wabun profile for composite mode: {}".format(
                active_wabun_profile
            )
        )

    patterns = []
    state = INTERNATIONAL
    cursor = 0

    while cursor < len(text):
        position, token = _find_next_control(text, cursor)
        if token is None:
            _append_segment(
                patterns,
                text[cursor:],
                state,
                active_wabun_profile,
                cursor,
                False,
            )
            cursor = len(text)
            break

        _append_segment(
            patterns,
            text[cursor:position],
            state,
            active_wabun_profile,
            cursor,
            True,
        )

        if token == "[ホレ]" or token in ("[DO]", "[NJ]"):
            if state != INTERNATIONAL:
                raise CompositeInputError(
                    "[ホレ] is only valid in INTERNATIONAL mode",
                    position,
                    token,
                )
            patterns.extend(_control_pattern(token, active_wabun_profile))
            state = WABUN
        elif token == "[ラタ:訂正]":
            if state != WABUN:
                raise CompositeInputError(
                    "[ラタ:訂正] is only valid in WABUN mode",
                    position,
                    token,
                )
            patterns.extend(_control_pattern(token, active_wabun_profile))
        else:
            if state != WABUN:
                raise CompositeInputError(
                    "[ラタ] is only valid in WABUN mode",
                    position,
                    token,
                )
            patterns.extend(_control_pattern(token, active_wabun_profile))
            state = INTERNATIONAL

        cursor = position + len(token)

    return _patterns_to_playback_sequence(patterns)


# Backward-compatible exception name for the former mixed-mode API.
MixedModeInputError = CompositeInputError
