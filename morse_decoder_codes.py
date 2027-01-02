"""Receiver Morse mappings built on the shared character model.

The common alphabet is defined only in morse_common.py. The receiver keeps
explicit extensions for symbols outside the ordinary shared character table.
Some extensions may have dedicated explicit-token aliases on the sender.
"""

from morse_catalog import (
    SourceRef,
    STANDARDIZATION_ABBREVIATION_ONLY,
    STANDARDIZATION_ITU_SIGNAL,
    STANDARDIZATION_NOT_BY_REGULATORS,
    STANDARDIZATION_SOURCE_DEPENDENT,
    STANDARDIZATION_UNSPECIFIED,
)
from morse_common import MORSE_CODE


# International extension symbols are kept out of the core shared character table.
# Matching sender mappings live in INTERNATIONAL_SENDER_EXTENSION_CODES;
# the receiver catalog keeps these entries in INTERNATIONAL_EXTENSION.
# All listed standard punctuation values are sourced from ITU-R M.1677-1.
INTERNATIONAL_EXTENSION_MAPPINGS = {
    "(": "-.--.",
    ")": "-.--.-",
    ":": "---...",
    "'": ".----.",
    ";": "-.-.-.",
    "_": "..--.-",
    "=": "-...-",
    "@": ".--.-.",
    "“”": ".-..-.",
}
RECEIVER_ONLY_MAPPINGS = INTERNATIONAL_EXTENSION_MAPPINGS  # legacy import alias

# ITU accented e is a receive-only International candidate. It deliberately
# stays out of MORSE_CODE so it cannot become an ordinary sender character.
INTERNATIONAL_RECEIVE_ONLY_MAPPINGS = {
    "accented e（アクセント付きe）": "..-..",
}

INTERNATIONAL_EXTENSION_ALIASES = {
    "'": ("’",),
    "=": ("BT",),
    "“”": ('"',),
}
RECEIVER_ONLY_ALIASES = INTERNATIONAL_EXTENSION_ALIASES  # legacy import alias

INTERNATIONAL_EXTENSION_STANDARDIZATION_STATUS = {
    "(": STANDARDIZATION_ITU_SIGNAL,
    ")": STANDARDIZATION_ITU_SIGNAL,
    ":": STANDARDIZATION_ITU_SIGNAL,
    "'": STANDARDIZATION_ITU_SIGNAL,
    ";": STANDARDIZATION_UNSPECIFIED,
    "_": STANDARDIZATION_UNSPECIFIED,
    "=": STANDARDIZATION_ITU_SIGNAL,
    "@": STANDARDIZATION_ITU_SIGNAL,
    "“”": STANDARDIZATION_ITU_SIGNAL,
}
RECEIVER_ONLY_STANDARDIZATION_STATUS = INTERNATIONAL_EXTENSION_STANDARDIZATION_STATUS  # legacy import alias

INTERNATIONAL_RECEIVE_ONLY_SOURCE_REFS = {
    "accented e（アクセント付きe）": (
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part I / 1.1.1 Letters",
            locator="Accented e — ..-..",
            verification_status="confirmed",
        ),
    ),
}

INTERNATIONAL_EXTENSION_SOURCE_REFS = {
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
    ":": (
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part I / 1.1.3 Punctuation marks and miscellaneous signs",
            locator="Colon or division sign [:] — ---...",
            verification_status="confirmed",
        ),
    ),
    "'": (
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part I / 1.1.3 Punctuation marks and miscellaneous signs",
            locator="Apostrophe ['] — .----.",
            verification_status="confirmed",
        ),
    ),
    ";": (
        SourceRef(
            source_id="HARCMT_MORSE_CODE_CHART_REV4",
            table="Extended punctuation",
            locator="Semicolon — -.-.-.",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="K3WWP_MORSE_CODE_PUNCTUATION",
            table="Punctuation marks",
            locator="Semicolon — -.-.-.",
            verification_status="confirmed",
        ),
    ),
    "_": (
        SourceRef(
            source_id="K3WWP_MORSE_CODE_PUNCTUATION",
            table="Punctuation marks",
            locator="Underscore — ..--.-",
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
RECEIVER_ONLY_SOURCE_REFS = INTERNATIONAL_EXTENSION_SOURCE_REFS  # legacy import alias

MORSE_CODE_DICT = dict(MORSE_CODE)
MORSE_CODE_DICT.update(INTERNATIONAL_EXTENSION_MAPPINGS)

# Retained as a compatibility mapping for code that imports the old name.
REVERSE_MORSE_CODE_DICT = {
    pattern: character for character, pattern in MORSE_CODE_DICT.items()
}


# Prosign patterns are decoded separately from ordinary characters.
# Bracketed CW notation is the text substitute for overline notation.
# AA is rendered as a line break, not as the two letters A and A.
# Alternate text notation for the same AR prosign; not a separate candidate.
INTERNATIONAL_ALIASES = {
    ",": ("MIM",),
}

INTERNATIONAL_SOURCE_REFS = {
    # K remains one ordinary International character. Its invitation-to-transmit
    # use is contextual, not a second physical-code candidate.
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
    ",": (
        SourceRef(
            source_id="MFJ_451_MORSE_MODEM_MANUAL",
            table="Morse abbreviations / prosigns",
            locator="MIM — comma; same physical sequence as comma --..--",
            verification_status="confirmed",
        ),
    ),
}

PROSIGN_ALIASES = {
    "AR": ("+",),
    "SK": ("VA",),
    "UNDERSTOOD": ("SN", "VE"),
}

PROCEDURAL_SIGNAL_ALIASES = {
    "CT": ("KA",),
}

PROSIGN_CODE_DICT = {
    "AA": ".-.-",
    "AR": ".-.-.",
    "BK": "-...-.-",
    "SK": "...-.-",
    "HH": "........",
    "KN": "-.--.",
    "CL": "-.-..-..",
    "UNDERSTOOD": "...-.",
    "AA_ALL_AFTER": ".-.-",
    "INT": "..-.-",
}

HISTORICAL_SIGNAL_CODE_DICT = {
    "RRRRR": ".-..-..-..-..-.",
}

DISTRESS_SIGNAL_CODE_DICT = {
    "SOS": "...---...",
}

PROCEDURAL_SIGNAL_CODE_DICT = {
    "AS": ".-...",
    "CT": "-.-.-",
}

PROSIGN_DISPLAY_VALUES = {
    "AA": "AA（改行）",
    "AR": "[AR]（メッセージ終了）",
    "BK": "[BK]（Break：中断要求／送受信交代）",
    "SK": "[SK]（End of work：交信終了）",
    "HH": "[HH]（訂正）",
    "KN": "KN（連続送信：指定局のみ応答）",
    "CL": "CL（連続送信：局閉鎖）",
    "UNDERSTOOD": "Understood（了解）",
    "AA_ALL_AFTER": "[AA]（All after：以降の部分）",
    "INT": "[INT]（Interrogatory：後続の信号を質問として示す）",
}

HISTORICAL_SIGNAL_DISPLAY_VALUES = {
    "RRRRR": "RRRRR（歴史的な受信完了信号）",
}

DISTRESS_SIGNAL_DISPLAY_VALUES = {
    "SOS": "SOS（遭難信号）",
}

PROCEDURAL_SIGNAL_DISPLAY_VALUES = {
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
    "KN": (
        SourceRef(
            source_id="IARU_R1_EOP_2026_4TH_EDITION",
            table="13.2.4 Calling Specific Stations / footnote 55",
            locator="Many operators treat continuous <KN> as a prosign; footnote states KN has not been standardized by regulators",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="A1_CLUB_CW_ABBREVIATIONS",
            table="CW略符号 / 下線付き略号",
            locator="KN is listed as an operational abbreviation; the page legend says underlined forms are sent together, but text extraction does not preserve the underline styling.",
            verification_status="confirmed",
        ),
    ),
    "CL": (
        SourceRef(
            source_id="IARU_R1_EOP_2010_3RD_EDITION",
            table="II.9.3 Prosigns / II.9.6 Closing codes",
            locator="CL is explicitly classified as a prosign meaning closing / closing down",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="KB6NU_CW_GEEK_PROSIGNS",
            table="Prosigns / CL",
            locator="CL is described as a prosign meaning closing; sent at the end of the final QSO transmission",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="IRA_2014_VA14_C3_40",
            table="Recommendation 1(e)",
            locator="CL is an abbreviation, sent as two separate letters",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="IARU_R1_EOP_2026_4TH_EDITION",
            table="10.3 Operational Abbreviations / 13.7 Concluding a QSO",
            locator="CL is listed as an abbreviation meaning station closing down; example uses <SK> CL E E as an ordinary abbreviation",
            verification_status="confirmed",
        ),
    ),
    "UNDERSTOOD": (
        SourceRef(
            source_id="ITU_R_M1677_1",
            table="Annex 1 / Part I / 1.1.3 Miscellaneous signs",
            locator="Understood — ...-.",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="MORSE_CODE_WORLD_INTERNATIONAL_MORSE2",
            table="Prosigns",
            locator="<SN> Understood; <VE> alternate notation — ...-.",
            verification_status="confirmed",
        ),
    ),
    "AA_ALL_AFTER": (
        SourceRef(
            source_id="US_ARMY_SSTS_56004A_RADIOTELEGRAPH_PROCEDURES",
            table="Appendix I / Radiotelegraph Prosigns",
            locator="AA — All after; over-scoring indicates single-character transmission",
            verification_status="confirmed",
        ),
    ),
    "INT": (
        SourceRef(
            source_id="US_ARMY_SSTS_56004A_RADIOTELEGRAPH_PROCEDURES",
            table="Appendix I / Radiotelegraph Prosigns and Appendix II / Operating Signals",
            locator="INT — Interrogatory; precedes an operating signal to ask a question",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="CALCULLA_MORSE_CODES",
            table="Procedure signs",
            locator="INT — ..-.- — Interrogative",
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

HISTORICAL_SIGNAL_SOURCE_REFS = {
    "RRRRR": (
        SourceRef(
            source_id="WIKIPEDIA_PROSIGNS_FOR_MORSE_CODE",
            table="Obsolete prosigns",
            locator="RRRRR — Receipt sign; later replaced by R",
            verification_status="secondary-source",
        ),
    ),
}

DISTRESS_SIGNAL_SOURCE_REFS = {
    "SOS": (
        SourceRef(
            source_id="MORSE_CODE_WORLD_INTERNATIONAL_MORSE2",
            table="Prosigns / SOS",
            locator="<SOS> Distress message — ...---...",
            verification_status="confirmed",
        ),
        SourceRef(
            source_id="ARRL_TALK_WITH_THE_HAND_MORSE",
            table="Morse Code / SOS",
            locator="SOS sent more or less as one continuous string; universal distress call",
            verification_status="confirmed",
        ),
    ),
}

PROCEDURAL_SIGNAL_SOURCE_REFS = {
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

PROSIGN_STANDARDIZATION_STATUS = {
    "AR": STANDARDIZATION_ITU_SIGNAL,
    "BK": STANDARDIZATION_ABBREVIATION_ONLY,
    "SK": STANDARDIZATION_ITU_SIGNAL,
    "HH": STANDARDIZATION_ITU_SIGNAL,
    "KN": STANDARDIZATION_NOT_BY_REGULATORS,
    "CL": STANDARDIZATION_SOURCE_DEPENDENT,
    "UNDERSTOOD": STANDARDIZATION_ITU_SIGNAL,
    "AA_ALL_AFTER": STANDARDIZATION_SOURCE_DEPENDENT,
    "INT": STANDARDIZATION_SOURCE_DEPENDENT,
}

PROCEDURAL_SIGNAL_STANDARDIZATION_STATUS = {
    "AS": STANDARDIZATION_ITU_SIGNAL,
    "CT": STANDARDIZATION_ITU_SIGNAL,
}

# Compatibility decoding remains intentionally limited to AA as line break.
PROSIGN_DECODE_DICT = {".-.-": "\n"}
