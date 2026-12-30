"""Shared text-to-playback encoder selection for the sender applications."""

from morse_common import encode_playback_sequence as encode_international_playback_sequence
from morse_wabun_text import encode_wabun_playback_sequence
from morse_catalog import PROFILE_AMATEUR_JOINED


MODE_INTERNATIONAL = "INTERNATIONAL"
MODE_WABUN_LEGAL = "WABUN_LEGAL"
MODE_WABUN_AMATEUR_JOINED = "WABUN_AMATEUR_JOINED"


def encode_playback_sequence(text, mode=MODE_INTERNATIONAL):
    """Encode text for the selected Morse profile.

    International remains the default and delegates to the existing encoder.
    Wabun legal mode uses the source-backed Japanese table and conservative
    normalization. Unsupported modes are rejected explicitly.
    """
    if mode == MODE_INTERNATIONAL:
        return encode_international_playback_sequence(text)
    if mode == MODE_WABUN_LEGAL:
        return encode_wabun_playback_sequence(text)
    if mode == MODE_WABUN_AMATEUR_JOINED:
        return encode_wabun_playback_sequence(
            text, active_profile=PROFILE_AMATEUR_JOINED
        )
    raise ValueError("unsupported Morse mode: {}".format(mode))
