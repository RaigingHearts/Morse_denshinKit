"""Ordinary Arabic numeral Morse assignments from common CW reference tables.

This is deliberately separate from the statutory Japanese Wabun table.
The values are direct digit tokens; no kanji aliases or Wabun abbreviated
numeral forms are defined here.
"""

from morse_catalog import (
    KIND_NUMBER,
    NAMESPACE_AMATEUR_NUMERIC,
    PROFILE_AMATEUR_NUMERIC,
    MorseEntry,
    SourceRef,
)


AMATEUR_NUMERIC_SOURCE_REFS = (
    SourceRef(
        source_id="A1_CLUB_INVITATION_TO_CW",
        table="モールス符号表／数字（欧文・和文共通）",
        locator="Invitation_to_CW.pdf 2ページ：数字1〜0",
        verification_status="confirmed",
    ),
    SourceRef(
        source_id="ROBERIN_MORSE_CODE_TRANSLATOR",
        table="欧文モールス符号表（A〜Z、数字）",
        locator="数字1〜0の一覧表",
        verification_status="confirmed",
    ),
    SourceRef(
        source_id="WEANKI_MORSE_CODE_ARTICLE",
        table="欧文のモールス信号一覧／数字0〜9",
        locator="数字0〜9の表",
        verification_status="confirmed",
    ),
    SourceRef(
        source_id="MORSE_CODE_WORKS_NUMBERS",
        table="Morse Code Numbers／Numbers 0 to 9",
        locator="標準数字符号の一覧表",
        verification_status="confirmed",
    ),
)


_DIGITS = (
    ("0", "-----"),
    ("1", ".----"),
    ("2", "..---"),
    ("3", "...--"),
    ("4", "....-"),
    ("5", "....."),
    ("6", "-...."),
    ("7", "--..."),
    ("8", "---.."),
    ("9", "----."),
)


def _entry(value, code):
    return MorseEntry(
        entry_id="international:amateur-numeric:{}".format(value),
        code=code,
        value=value,
        namespace=NAMESPACE_AMATEUR_NUMERIC,
        kind=KIND_NUMBER,
        profile_ids=(PROFILE_AMATEUR_NUMERIC,),
        source_refs=AMATEUR_NUMERIC_SOURCE_REFS,
    )


AMATEUR_NUMERIC_ENTRIES = tuple(
    _entry(value, code)
    for value, code in _DIGITS
) + tuple(
    _entry(chr(ord(value) + 0xFEE0), code)
    for value, code in _DIGITS
)
