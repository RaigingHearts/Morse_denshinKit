"""Receiver Morse mappings built on the shared character model.

The common alphabet is defined only in morse_common.py. The receiver keeps
explicit legacy extensions for symbols that are not currently enabled for
sending; these are intentionally separate from the shared model.
"""

from morse_catalog import SourceRef
from morse_common import MORSE_CODE


# Receiver-only symbols are kept out of the shared sender character model.
# The quotation-mark mapping is sourced independently from ITU-R M.1677-1.
RECEIVER_ONLY_MAPPINGS = {
    "(": "-.--.",
    ")": "-.--.-",
    "=": "-...-",
    "+": ".-.-.",
    "@": ".--.-.",
    "“”": ".-..-.",
}

RECEIVER_ONLY_SOURCE_REFS = {
    "=": (
        SourceRef(
            source_id="AC6V_MORSE_OPERATING_AIDS",
            table="Prosigns and other procedural signals",
            locator="BT — Separation; same physical code as equals sign",
            verification_status="confirmed",
        ),
    ),
    "“”": (
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part I / 1.1.3 Punctuation marks and miscellaneous signs",
            locator='Inverted commas (quotation marks) [“ ”] — .-..-.',
            verification_status="confirmed",
        ),
    ),
}

MORSE_CODE_DICT = dict(MORSE_CODE)
MORSE_CODE_DICT.update(RECEIVER_ONLY_MAPPINGS)

# Retained as a compatibility mapping for code that imports the old name.
REVERSE_MORSE_CODE_DICT = {
    pattern: character for character, pattern in MORSE_CODE_DICT.items()
}


# Prosign patterns are decoded separately from ordinary characters.
# AA is rendered as a line break, not as the two letters A and A.
PROSIGN_CODE_DICT = {"AA": ".-.-"}
PROSIGN_DECODE_DICT = {pattern: "\n" for pattern in PROSIGN_CODE_DICT.values()}
