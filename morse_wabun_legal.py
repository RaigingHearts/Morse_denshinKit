"""Japanese Wabun mappings transcribed from the current legal table.

Source: 無線局運用規則（昭和二十五年電波監理委員会規則第十七号）
別表第一号（第十二条関係）1 和文.
The table is the version in force from 2026-07-23. No amateur-only or
unverified extensions are included in this module.
"""

from morse_catalog import (
    KIND_CHARACTER,
    KIND_DAKUTEN,
    KIND_HANDAKUTEN,
    KIND_NUMBER,
    KIND_SYMBOL,
    NAMESPACE_WABUN,
    PROFILE_JP_LEGAL,
    MorseCatalog,
    MorseEntry,
    SourceRef,
)


WABUN_LEGAL_SOURCE_ID = "JP_RADIO_OPERATION_RULES_325M50080000017"
WABUN_LEGAL_SOURCE_URL = "https://laws.e-gov.go.jp/law/325M50080000017"
WABUN_LEGAL_TABLE = "別表第一号／1 和文"


def _entry(entry_id, value, code, kind, locator):
    return MorseEntry(
        entry_id=entry_id,
        code=code,
        value=value,
        namespace=NAMESPACE_WABUN,
        kind=kind,
        profile_ids=(PROFILE_JP_LEGAL,),
        source_refs=(
            SourceRef(
                source_id=WABUN_LEGAL_SOURCE_ID,
                table=WABUN_LEGAL_TABLE,
                locator=locator,
                verification_status="confirmed",
            ),
        ),
    )


_KANA = (
    ("イ", ".-", "一 文字／イ"),
    ("ロ", ".-.-", "一 文字／ロ"),
    ("ハ", "-...", "一 文字／ハ"),
    ("ニ", "-.-.", "一 文字／ニ"),
    ("ホ", "-..", "一 文字／ホ"),
    ("ヘ", ".", "一 文字／ヘ"),
    ("ト", "..-..", "一 文字／ト"),
    ("チ", "..-.", "一 文字／チ"),
    ("リ", "--.", "一 文字／リ"),
    ("ヌ", "....", "一 文字／ヌ"),
    ("ル", "-.--.", "一 文字／ル"),
    ("ヲ", ".---", "一 文字／ヲ"),
    ("ワ", "-.-", "一 文字／ワ"),
    ("カ", ".-..", "一 文字／カ"),
    ("ヨ", "--", "一 文字／ヨ"),
    ("タ", "-.", "一 文字／タ"),
    ("レ", "---", "一 文字／レ"),
    ("ソ", "---.", "一 文字／ソ"),
    ("ツ", ".--.", "一 文字／ツ"),
    ("ネ", "--.-", "一 文字／ネ"),
    ("ナ", ".-.", "一 文字／ナ"),
    ("ラ", "...", "一 文字／ラ"),
    ("ム", "-", "一 文字／ム"),
    ("ウ", "..-", "一 文字／ウ"),
    ("ヰ", ".-..-", "一 文字／ヰ"),
    ("ノ", "..--", "一 文字／ノ"),
    ("オ", ".-...", "一 文字／オ"),
    ("ク", "...-", "一 文字／ク"),
    ("ヤ", ".--", "一 文字／ヤ"),
    ("マ", "-..-", "一 文字／マ"),
    ("ケ", "-.--", "一 文字／ケ"),
    ("フ", "--..", "一 文字／フ"),
    ("コ", "----", "一 文字／コ"),
    ("エ", "-.---", "一 文字／エ"),
    ("テ", ".-.--", "一 文字／テ"),
    ("ア", "--.--", "一 文字／ア"),
    ("サ", "-.-.-", "一 文字／サ"),
    ("キ", "-.-..", "一 文字／キ"),
    ("ユ", "-..--", "一 文字／ユ"),
    ("メ", "-...-", "一 文字／メ"),
    ("ミ", "..-.-", "一 文字／ミ"),
    ("シ", "--.-.", "一 文字／シ"),
    ("ヱ", ".--..", "一 文字／ヱ"),
    ("ヒ", "--..-", "一 文字／ヒ"),
    ("モ", "-..-.", "一 文字／モ"),
    ("セ", ".---.", "一 文字／セ"),
    ("ス", "---.-", "一 文字／ス"),
    ("ン", ".-.-.", "一 文字／ン"),
)

_NUMBERS = (
    ("一", ".----", "二 数字／一"),
    ("二", "..---", "二 数字／二"),
    ("三", "...--", "二 数字／三"),
    ("四", "....-", "二 数字／四"),
    ("五", ".....", "二 数字／五"),
    ("六", "-....", "二 数字／六"),
    ("七", "--...", "二 数字／七"),
    ("八", "---..", "二 数字／八"),
    ("九", "----.", "二 数字／九"),
    ("〇", "-----", "二 数字／〇"),
)

_DIACRITICS = (
    ("゛", "..", KIND_DAKUTEN, "一 文字／濁点"),
    ("゜", "..--.", KIND_HANDAKUTEN, "一 文字／半濁点"),
)

_SYMBOLS = (
    ("ー", ".--.-", "三 記号／長音"),
    ("、", ".-.-.-", "三 記号／区切点"),
    ("」", ".-.-..", "三 記号／段落"),
    ("（", "-.--.-", "三 記号／左括弧"),
    ("）", ".-..-.", "三 記号／右括弧"),
    ("／", "-..-.", "三 記号／斜線又は除法"),
    ("＝", "-...-", "三 記号／二重線"),
    ("＋", ".-.-.", "三 記号／十字符又は加算"),
    ("“”", ".-..-.-", "三 記号／引用符"),
    ("×", "-..-", "三 記号／乗算"),
    ("＠", ".--.-.", "三 記号／単価記号"),
)


WABUN_LEGAL_ENTRIES = tuple(
    _entry("wabun:jp-legal:kana:{}".format(value), value, code,
           KIND_CHARACTER, locator)
    for value, code, locator in _KANA
) + tuple(
    _entry("wabun:jp-legal:number:{}".format(value), value, code,
           KIND_NUMBER, locator)
    for value, code, locator in _NUMBERS
) + tuple(
    _entry("wabun:jp-legal:diacritic:{}".format(value), value, code,
           kind, locator)
    for value, code, kind, locator in _DIACRITICS
) + tuple(
    _entry("wabun:jp-legal:symbol:{}".format(value), value, code,
           KIND_SYMBOL, locator)
    for value, code, locator in _SYMBOLS
)

WABUN_LEGAL_CATALOG = MorseCatalog(WABUN_LEGAL_ENTRIES)
