import unittest

from morse_common import encode_playback_sequence, encode_text
from morse_decoder_codes import PROSIGN_CODE_DICT
from morse_catalog import NAMESPACE_PROSIGN
from morse_decoder_catalog import build_receiver_catalog, INTERNATIONAL_RECEIVE_NAMESPACES


class BkProsignContractTests(unittest.TestCase):
    def test_bracketed_bk_is_one_continuous_prosign_token(self):
        self.assertEqual(encode_text("[BK]"), ["-...-.-"])
        self.assertEqual(encode_playback_sequence("[BK]"), "-...-.-")

    def test_unbracketed_bk_remains_two_ordinary_letters(self):
        self.assertEqual(
            encode_playback_sequence("BK"),
            "-..." + "\\001" + "-.-",
        )

    def test_receiver_registers_continuous_bk_prosign_candidate(self):
        self.assertEqual(PROSIGN_CODE_DICT["BK"], "-...-.-")
        catalog = build_receiver_catalog()
        resolution = catalog.resolve(
            "-...-.-",
            active_namespaces=INTERNATIONAL_RECEIVE_NAMESPACES,
        )
        self.assertTrue(
            any(
                candidate.namespace == NAMESPACE_PROSIGN
                and candidate.value.startswith("[BK]")
                for candidate in resolution.filtered_candidates
            )
        )


if __name__ == "__main__":
    unittest.main()
