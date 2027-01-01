"""Shared text-to-playback encoder selection for the sender applications."""
from morse_common import encode_playback_sequence as encode_international_playback_sequence
from morse_wabun_text import encode_wabun_playback_sequence
from morse_catalog import PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC
from morse_composite_mode import encode_composite_playback_sequence

# Backward-compatible function alias for existing integrations.
encode_mixed_mode_playback_sequence = encode_composite_playback_sequence

MODE_INTERNATIONAL = "INTERNATIONAL"
MODE_WABUN_AMATEUR_JOINED = "WABUN_AMATEUR_JOINED"
MODE_WABUN_AMATEUR_ABBREVIATED_NUMERIC = "WABUN_AMATEUR_ABBREVIATED_NUMERIC"
MODE_COMPOSITE_AMATEUR_JOINED = "COMPOSITE_AMATEUR_JOINED"
MODE_COMPOSITE_WABUN_ABBREVIATED_NUMERIC = "COMPOSITE_WABUN_ABBREVIATED_NUMERIC"

# Backward-compatible names and literal values for former "mixed" callers.
LEGACY_MODE_MIXED_AMATEUR_JOINED = "MIXED_AMATEUR_JOINED"
LEGACY_MODE_MIXED_WABUN_ABBREVIATED_NUMERIC = "MIXED_WABUN_ABBREVIATED_NUMERIC"
MODE_MIXED_AMATEUR_JOINED = MODE_COMPOSITE_AMATEUR_JOINED
MODE_MIXED_WABUN_ABBREVIATED_NUMERIC = MODE_COMPOSITE_WABUN_ABBREVIATED_NUMERIC


def encode_playback_sequence(text, mode=MODE_INTERNATIONAL):
    """Encode text for the selected operating mode."""
    if mode == MODE_INTERNATIONAL:
        return encode_international_playback_sequence(text)
    if mode == MODE_WABUN_AMATEUR_JOINED:
        return encode_wabun_playback_sequence(text)
    if mode == MODE_WABUN_AMATEUR_ABBREVIATED_NUMERIC:
        return encode_wabun_playback_sequence(
            text, active_profile=PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC
        )
    if mode in (MODE_COMPOSITE_AMATEUR_JOINED, LEGACY_MODE_MIXED_AMATEUR_JOINED):
        return encode_composite_playback_sequence(text)
    if mode in (MODE_COMPOSITE_WABUN_ABBREVIATED_NUMERIC, LEGACY_MODE_MIXED_WABUN_ABBREVIATED_NUMERIC):
        return encode_composite_playback_sequence(
            text,
            active_wabun_profile=PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
        )
    raise ValueError("unsupported Morse mode: {}".format(mode))
