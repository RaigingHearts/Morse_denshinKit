"""Reference-backed non-legal Wabun symbol aliases.

These entries are kept outside the statutory JP_LEGAL catalog and are
available in the amateur joined and abbreviated-numeric operating profiles.
"""

from morse_catalog import (
    KIND_SYMBOL,
    NAMESPACE_WABUN,
    PROFILE_AMATEUR_JOINED,
    PROFILE_AMATEUR_JOINED_EXTENDED,
    PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
    MorseEntry,
    SourceRef,
)


WABUN_PERIOD_EXTENSION_ENTRY = MorseEntry(
    entry_id="wabun:extension:amateur-joined:period",
    code=".-.-.-",
    value="。",
    namespace=NAMESPACE_WABUN,
    kind=KIND_SYMBOL,
    profile_ids=(
        PROFILE_AMATEUR_JOINED,
        PROFILE_AMATEUR_JOINED_EXTENDED,
        PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
    ),
    source_refs=(
        SourceRef(
            source_id="MORSE_REFERENCE_CHECK_SHEET_20261226",
            table="標準モールス符号確認シート／Sheet1",
            locator="ID052: .-.-.-／.または句点「。」",
            verification_status="unverified",
        ),
        SourceRef(
            source_id="JARL_MORSE_TABLE_2017",
            table="和文・欧文早見表",
            locator="1ページ最下段：和文「、」と欧文「.」の同一符号",
            verification_status="supporting-context",
        ),
        SourceRef(
            source_id="A1_CLUB_JAP_WABUN_TABLE",
            table="和文符号（イロハ）と欧文(ABC)との対応表",
            locator="「、区切点」と欧文「.」の対応行",
            verification_status="supporting-context",
        ),
    ),
)


WABUN_REFERENCE_EXTENSION_ENTRIES = (WABUN_PERIOD_EXTENSION_ENTRY,)
