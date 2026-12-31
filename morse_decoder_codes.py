"""Receiver Morse mappings built on the shared character model.

The common alphabet is defined only in morse_common.py. The receiver keeps
explicit extensions for symbols outside the ordinary shared character table.
Some extensions may have dedicated explicit-token aliases on the sender.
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
    "(": (
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part I / 1.1.3 Punctuation marks and miscellaneous signs",
            locator="Left-hand bracket (parenthesis) [(] — -.--.",
            verification_status="confirmed",
        ),
    ),
    ")": (
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part I / 1.1.3 Punctuation marks and miscellaneous signs",
            locator="Right-hand bracket (parenthesis) [)] — -.--.-",
            verification_status="confirmed",
        ),
    ),
    "+": (
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part I / 1.1.3 Punctuation marks and miscellaneous signs",
            locator="Cross or addition sign [+] — .-.-.",
            verification_status="confirmed",
        ),
    ),
    "@": (
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part I / 1.1.3 Punctuation marks and miscellaneous signs",
            locator="Commercial at [@] — .--.-.",
            verification_status="confirmed",
        ),
    ),
    "=": (
        SourceRef(
            source_id="AC6V_MORSE_OPERATING_AIDS",
            table="Prosigns and other procedural signals",
            locator="BT — Separation; same physical code as equals sign",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part I / 1.1.3 and Part II / 3",
            locator="Double hyphen [=] — -...-; separator in telegram structure",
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
# Bracketed CW notation is the text substitute for overline notation.
# AA is rendered as a line break, not as the two letters A and A.
PROSIGN_CODE_DICT = {
    "AA": ".-.-",
    "AR": ".-.-.",
    "BK": "-...-.-",
    "SK": "...-.-",
    "HH": "........",
}

PROCEDURAL_SIGNAL_CODE_DICT = {
    "K": "-.-",
    "AS": ".-...",
    "CT": "-.-.-",
}

PROSIGN_DISPLAY_VALUES = {
    "AA": "AA（改行）",
    "AR": "[AR]（メッセージ終了）",
    "BK": "[BK]（Break：中断要求／送受信交代）",
    "SK": "[SK]（End of work：交信終了）",
    "HH": "[HH]（訂正）",
}

PROCEDURAL_SIGNAL_DISPLAY_VALUES = {
    "K": "[K]（送信要求）",
    "AS": "[AS]（Wait：待て）",
    "CT": "[CT]（Starting signal：開始信号）",
}

PROSIGN_SOURCE_REFS = {
    "AA": (
        SourceRef(
            source_id="AC6V_MORSE_OPERATING_AIDS",
            table="Morse Code Operating Aids / Prosigns",
            locator="AA — End Of Line",
            verification_status="confirmed",
        ),
    ),
    "AR": (
        SourceRef(
            source_id="IARU_R1_EOP_2026_4TH_EDITION",
            table="13.2.4 CW procedural signals / Prosigns",
            locator="AR — end of message / end of transmission",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part I / 1.1.3 and Part II / 5-6",
            locator="Cross or addition sign (+) — .-.-.; telegram termination signal",
            verification_status="confirmed",
        ),
    ),
    "BK": (
        SourceRef(
            source_id="IARU_R1_EOP_2026_4TH_EDITION",
            table="CW operating abbreviations and procedural signals",
            locator="BK — Break; continuous B-K form is represented as one prosign in applicable operating practice",
            verification_status="confirmed",
        ),
    ),
    "SK": (
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part II",
            locator="End of work signal — ...-.-",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="IARU_R1_EOP_2026_4TH_EDITION",
            table="13.8.2 CW QSO example",
            locator="<SK> used at QSO closure",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="MORSE_CODE_WORLD_INTERNATIONAL_MORSE2",
            table="Prosigns",
            locator="<SK> End of transmission — ...-.-",
            verification_status="confirmed",
        ),
    ),
    "HH": (
        SourceRef(
            source_id="AC6V_MORSE_OPERATING_AIDS",
            table="Morse Code Operating Aids / Prosigns",
            locator="HH — Error in sending; eight dits",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part I / 1.1.3",
            locator="Error (eight dots) — ........",
            verification_status="confirmed",
        ),
    ),
}

PROCEDURAL_SIGNAL_SOURCE_REFS = {
    "K": (
        SourceRef(
            source_id="IARU_R1_EOP_2026_4TH_EDITION",
            table="13.2.4 CW procedural signals / Prosigns",
            locator="K — single-letter invitation to transmit; physical code -.-",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part II / 6",
            locator="Invitation to transmit signal K (−.−)",
            verification_status="confirmed",
        ),
    ),
    "AS": (
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part II",
            locator="Wait signal — .-...",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="MORSE_CODE_WORLD_INTERNATIONAL_MORSE2",
            table="Prosigns",
            locator="<AS> Wait — .-...",
            verification_status="confirmed",
        ),
    ),
    "CT": (
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part II",
            locator="Starting signal — -.-.-",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="MORSE_CODE_WORLD_INTERNATIONAL_MORSE2",
            table="Prosigns",
            locator="<CT> Start copying — -.-.-",
            verification_status="confirmed",
        ),
    ),
}

# Compatibility decoding remains intentionally limited to AA as line break.
PROSIGN_DECODE_DICT = {".-.-": "\\n"}
