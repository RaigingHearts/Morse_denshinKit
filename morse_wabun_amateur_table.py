"""Amateur Wabun mapping data transcribed from A1 CLUB's published table.

The statutory transcription in morse_wabun_legal.py is retained for archival
reference only and is not imported by runtime code.
"""
from morse_catalog import (
    KIND_CHARACTER, KIND_DAKUTEN, KIND_HANDAKUTEN, KIND_SYMBOL,
    NAMESPACE_WABUN, PROFILE_AMATEUR_WABUN, MorseEntry, SourceRef,
)
AMATEUR_WABUN_SOURCE_ID = "A1_CLUB_JAP_WABUN_TABLE"
AMATEUR_WABUN_SOURCE_URL = "https://a1club.org/wabun/wabun.html"
AMATEUR_WABUN_TABLE = "和文符号（イロハ）と欧文(ABC)との対応表"


def _entry(value, code, kind, locator):
    return MorseEntry(
        entry_id="amateur-wabun:{}".format(value), code=code, value=value,
        namespace=NAMESPACE_WABUN, kind=kind,
        profile_ids=(PROFILE_AMATEUR_WABUN,),
        source_refs=(SourceRef(
            source_id=AMATEUR_WABUN_SOURCE_ID, table=AMATEUR_WABUN_TABLE,
            locator=locator, verification_status="confirmed",
        ),),
    )


_KANA = (
    ("イ", ".-"), ("ロ", ".-.-"), ("ハ", "-..."), ("ニ", "-.-."),
    ("ホ", "-.."), ("ヘ", "."), ("ト", "..-.."), ("チ", "..-."),
    ("リ", "--."), ("ヌ", "...."), ("ル", "-.--."), ("ヲ", ".---"),
    ("ワ", "-.-"), ("カ", ".-.."), ("ヨ", "--"), ("タ", "-."),
    ("レ", "---"), ("ソ", "---."), ("ツ", ".--."), ("ネ", "--.-"),
    ("ナ", ".-."), ("ラ", "..."), ("ム", "-"), ("ウ", "..-"),
    ("ヰ", ".-..-"), ("ノ", "..--"), ("オ", ".-..."), ("ク", "...-"),
    ("ヤ", ".--"), ("マ", "-..-"), ("ケ", "-.--"), ("フ", "--.."),
    ("コ", "----"), ("エ", "-.---"), ("テ", ".-.--"), ("ア", "--.--"),
    ("サ", "-.-.-"), ("キ", "-.-.."), ("ユ", "-..--"), ("メ", "-...-"),
    ("ミ", "..-.-"), ("シ", "--.-."), ("ヱ", ".--.."), ("ヒ", "--..-"),
    ("モ", "-..-."), ("セ", ".---."), ("ス", "---.-"), ("ン", ".-.-."),
)
_MARKS = (("゛", "..", KIND_DAKUTEN), ("゜", "..--.", KIND_HANDAKUTEN))
_SYMBOLS = (
    ("ー", ".--.-"), ("（", "-.--.-"), ("）", ".-..-."),
    ("、", ".-.-.-"), ("」", ".-.-.."),
)
AMATEUR_WABUN_ENTRIES = tuple(
    _entry(v, c, KIND_CHARACTER, "和文欄／{}".format(v)) for v, c in _KANA
) + tuple(
    _entry(v, c, k, "和文欄／{}".format(v)) for v, c, k in _MARKS
) + tuple(
    _entry(v, c, KIND_SYMBOL, "和文欄／{}".format(v)) for v, c in _SYMBOLS
)
