"""Japanese Wabun abbreviated numeral assignments.

The abbreviated forms are kept separate from ordinary Arabic numerals.
They are opt-in only and never inherited by AMATEUR_JOINED.
"""

from morse_catalog import (
    KIND_NUMBER,
    NAMESPACE_WABUN_ABBREVIATED_NUMERIC,
    PROFILE_WABUN_ABBREVIATED_NUMERIC,
    MorseEntry,
    SourceRef,
)


WABUN_ABBREVIATED_NUMERIC_SOURCE_REFS = (
    SourceRef(
        source_id="POTAMO_MORSE_REFERENCE",
        table="和文の表／数字の略体",
        locator="数字の略体 1〜0 の一覧と、通常数字との比較表",
        verification_status="confirmed",
    ),
    SourceRef(
        source_id="JO1NDG_AMATEUR_RADIO_GLOSSARY",
        table="数字（和文も同じ）・数字の略体",
        locator="モールス・コード／数字（和文も同じ）・数字の略体の一覧表",
        verification_status="confirmed",
    ),
    SourceRef(
        source_id="SUZUKI_AMATEUR_RADIO_REFERENCE",
        table="数字（和文も同じ）／数字の略体",
        locator="通常数字と略体数字を並べた一覧表",
        verification_status="confirmed",
    ),
)


_ABBREVIATED_DIGITS = (
    ("0", "-"),
    ("1", ".-"),
    ("2", "..-"),
    ("3", "...-"),
    ("4", "....-"),
    ("5", "....."),
    ("6", "-...."),
    ("7", "-..."),
    ("8", "-.."),
    ("9", "-."),
)


def _entry(value, code):
    return MorseEntry(
        entry_id="wabun-abbreviated-numeric:{}".format(value),
        code=code,
        value=value,
        namespace=NAMESPACE_WABUN_ABBREVIATED_NUMERIC,
        kind=KIND_NUMBER,
        profile_ids=(PROFILE_WABUN_ABBREVIATED_NUMERIC,),
        source_refs=WABUN_ABBREVIATED_NUMERIC_SOURCE_REFS,
    )


WABUN_ABBREVIATED_NUMERIC_ENTRIES = tuple(
    _entry(value, code)
    for value, code in _ABBREVIATED_DIGITS
) + tuple(
    _entry(chr(ord(value) + 0xFEE0), code)
    for value, code in _ABBREVIATED_DIGITS
)
