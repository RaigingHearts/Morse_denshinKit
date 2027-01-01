"""Contract tests for International/Wabun composite telegraphy."""

import unittest

from morse_composite_mode import (
    CompositeInputError,
    encode_composite_playback_sequence,
)
from morse_mixed_mode import (
    MixedModeInputError,
    encode_mixed_mode_playback_sequence,
)
from morse_catalog import PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC
from morse_decoder_core import CompositeReceiveSessionState, ReceiveSessionState
from morse_encoding import (
    MODE_COMPOSITE_AMATEUR_JOINED,
    MODE_COMPOSITE_WABUN_ABBREVIATED_NUMERIC,
    MODE_MIXED_AMATEUR_JOINED,
    MODE_MIXED_WABUN_ABBREVIATED_NUMERIC,
    LEGACY_MODE_MIXED_AMATEUR_JOINED,
    LEGACY_MODE_MIXED_WABUN_ABBREVIATED_NUMERIC,
    encode_mixed_mode_playback_sequence as legacy_facade_encoder,
    encode_playback_sequence,
)


class CompositeTelegraphyContractTests(unittest.TestCase):
    def test_composite_encoder_accepts_repeated_hore_rata_transitions(self):
        message = (
            "TEST 123 [ホレ] テスト １２３ [ラタ] "
            "456 BT [ホレ] ４５６ デス [ラタ] AR"
        )
        sequence = encode_composite_playback_sequence(message)
        self.assertTrue(sequence)
        self.assertEqual(sequence.count("-..---"), 2)
        self.assertEqual(sequence.count("...-."), 2)
        self.assertEqual(
            sequence,
            encode_playback_sequence(message, MODE_COMPOSITE_AMATEUR_JOINED),
        )

    def test_abbreviated_numeric_profile_is_available_in_composite_mode(self):
        message = "A[ホレ]123[ラタ]B"
        self.assertEqual(
            encode_playback_sequence(
                message, MODE_COMPOSITE_WABUN_ABBREVIATED_NUMERIC
            ),
            encode_composite_playback_sequence(
                message,
                active_wabun_profile=PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
            ),
        )

    def test_legacy_mixed_api_and_constants_remain_compatible(self):
        message = "A[ホレ]カ[ラタ]B"
        self.assertEqual(legacy_facade_encoder(message), encode_composite_playback_sequence(message))
        self.assertEqual(
            encode_mixed_mode_playback_sequence(message),
            encode_composite_playback_sequence(message),
        )
        self.assertIs(MixedModeInputError, CompositeInputError)
        self.assertEqual(MODE_MIXED_AMATEUR_JOINED, MODE_COMPOSITE_AMATEUR_JOINED)
        self.assertEqual(
            encode_playback_sequence(message, LEGACY_MODE_MIXED_AMATEUR_JOINED),
            encode_composite_playback_sequence(message),
        )
        self.assertEqual(
            MODE_MIXED_WABUN_ABBREVIATED_NUMERIC,
            MODE_COMPOSITE_WABUN_ABBREVIATED_NUMERIC,
        )
        self.assertEqual(
            encode_playback_sequence(
                "A[ホレ]123[ラタ]B",
                LEGACY_MODE_MIXED_WABUN_ABBREVIATED_NUMERIC,
            ),
            encode_playback_sequence(
                "A[ホレ]123[ラタ]B",
                MODE_COMPOSITE_WABUN_ABBREVIATED_NUMERIC,
            ),
        )

    def test_receiver_session_uses_composite_telegraphy_name_with_legacy_alias(self):
        self.assertIs(CompositeReceiveSessionState, ReceiveSessionState)

    def test_invalid_repeated_hore_is_rejected(self):
        with self.assertRaises(CompositeInputError):
            encode_composite_playback_sequence("A[ホレ]カ[ホレ]キ")

    def test_rata_in_international_segment_is_rejected(self):
        with self.assertRaises(CompositeInputError):
            encode_composite_playback_sequence("A[ラタ]B")


if __name__ == "__main__":
    unittest.main()
