"""Receiver Morse mappings built on the shared character model.

The common alphabet is defined only in morse_common.py. The receiver keeps
explicit legacy extensions for symbols that are not currently enabled for
sending; these are intentionally separate from the shared model.
"""

from morse_common import MORSE_CODE


# Receiver-only legacy symbols. Their standardization and sender support
# remain undecided; retaining them avoids silently removing receive behavior.
RECEIVER_ONLY_MAPPINGS = {
    "(": "-.--.",
    ")": "-.--.-",
    "=": "-...-",
    "+": ".-.-.",
    "@": ".--.-.",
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
PROSIGN_DECODE_DICT = {pattern: "\\n" for pattern in PROSIGN_CODE_DICT.values()}
