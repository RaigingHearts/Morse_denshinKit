"""Amateur Wabun operating catalog and explicit control tokens.

The control-token meanings and physical sequences are documented in
docs/amateur-wabun-conventions.md. The joined catalog composes independently sourced amateur Wabun,
ordinary numeric, reference-extension, and amateur control data.
"""

from morse_catalog import (
    KIND_CONTROL,
    NAMESPACE_APPLICATION_CONTROL,
    PROFILE_AMATEUR_JOINED,
    PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
    TRANSMISSION_FORM_CONTINUOUS,
    MorseCatalog,
    MorseEntry,
    SourceRef,
)
from morse_wabun_amateur_table import AMATEUR_WABUN_ENTRIES
from morse_wabun_extensions import WABUN_REFERENCE_EXTENSION_ENTRIES
from morse_amateur_numbers import AMATEUR_NUMERIC_ENTRIES
from morse_wabun_abbreviated_numbers import WABUN_ABBREVIATED_NUMERIC_ENTRIES


AMATEUR_WABUN_SOURCE_ID = "A1_CLUB_WABUN_OPERATION_CONVENTIONS"
AMATEUR_WABUN_SOURCE_URL = "https://a1club.org/info/wabun/rensyu.html"
AMATEUR_WABUN_FAQ_SOURCE_ID = "A1_CLUB_FAQ_HORE_RATA"
AMATEUR_WABUN_FAQ_SOURCE_URL = "https://www.a1club.org/faq/faq-22.htm"


def _control_entry(entry_id, value, code, locator, source_id, table,
                   aliases=(), additional_source_refs=()):
    return MorseEntry(
        entry_id=entry_id,
        code=code,
        value=value,
        namespace=NAMESPACE_APPLICATION_CONTROL,
        kind=KIND_CONTROL,
        transmission_form=TRANSMISSION_FORM_CONTINUOUS,
        profile_ids=(PROFILE_AMATEUR_JOINED, PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC),
        aliases=aliases,
        source_refs=(
            SourceRef(
                source_id=AMATEUR_WABUN_SOURCE_ID,
                table="A1 CLUB 和文符号練習",
                locator="「ホレとラタ」／{}".format(value),
                verification_status="confirmed",
            ),
            SourceRef(
                source_id=source_id,
                table=table,
                locator=locator,
                verification_status="confirmed",
            ),
        ) + tuple(additional_source_refs),
    )


AMATEUR_WABUN_CONTROL_ENTRIES = (
    _control_entry(
        "amateur-wabun:control:hore",
        "[ホレ]",
        "-..---",
        "「ホレとラタ」／ホレの符号",
        AMATEUR_WABUN_FAQ_SOURCE_ID,
        "アマチュア和文電信の運用符号",
        aliases=("DO", "NJ"),
        additional_source_refs=(
            SourceRef(
                source_id="MORSE_CODE_WORLD_INTERNATIONAL_MORSE2",
                table="Prosigns",
                locator="<DO> Change to wabun code — -..---",
                verification_status="confirmed",
            ),
            SourceRef(
                source_id="WIKIPEDIA_PROSIGNS_FOR_MORSE_CODE",
                table="International Morse code / prosigns",
                locator="NJ — Shift to Wabun code; same concatenated code -..---",
                verification_status="secondary-source",
            ),
        ),
    ),
    _control_entry(
        "amateur-wabun:control:rata",
        "[ラタ]",
        "...-.",
        "「ホレとラタ」／ラタの符号",
        AMATEUR_WABUN_FAQ_SOURCE_ID,
        "アマチュア和文電信の運用符号",
    ),
)

AMATEUR_WABUN_CATALOG = MorseCatalog(
    AMATEUR_WABUN_ENTRIES + WABUN_REFERENCE_EXTENSION_ENTRIES
    + AMATEUR_WABUN_CONTROL_ENTRIES
    + AMATEUR_NUMERIC_ENTRIES
    + WABUN_ABBREVIATED_NUMERIC_ENTRIES
)
