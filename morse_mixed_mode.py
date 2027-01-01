"""Backward-compatible import path for the composite telegraphy encoder."""

from morse_composite_mode import (
    INTERNATIONAL,
    WABUN,
    CONTROL_TOKENS,
    CompositeInputError,
    MixedModeInputError,
    encode_composite_playback_sequence,
)

# Historical API aliases. New code should use the composite terminology.
encode_mixed_mode_playback_sequence = encode_composite_playback_sequence

__all__ = (
    "INTERNATIONAL",
    "WABUN",
    "CONTROL_TOKENS",
    "CompositeInputError",
    "MixedModeInputError",
    "encode_composite_playback_sequence",
    "encode_mixed_mode_playback_sequence",
)
