"""Application-wide phrase and lookup data.

Personal operator settings are loaded separately from the ignored
user_config.py file through user_settings.py.
"""

from .user_settings import (
    MY_CALLSIGN,
    MY_NAME,
    MY_STATE,
    MY_CITY,
    THEIR_CALLSIGN,
    THEIR_STATIONS,
)

# モールス信号の文字マッピング
MORSE_TAB = {
    'A': '.-',          'a': '.-',
    'B': '-...',        'b': '-...',
    'C': '-.-.',        'c': '-.-.',
    'D': '-..',         'd': '-..',
    'E': '.',           'e': '.',
    'F': '..-.',        'f': '..-.',
    'G': '--.',         'g': '--.',
    'H': '....',        'h': '....',
    'I': '..',          'i': '..',
    'J': '.---',        'j': '.---',
    'K': '-.-',         'k': '-.-',
    'L': '.-..',        'l': '.-..',
    'M': '--',          'm': '--',
    'N': '-.',          'n': '-.',
    'O': '---',         'o': '---',
    'P': '.--.',        'p': '.--.',
    'Q': '--.-',        'q': '--.-',
    'R': '.-.',         'r': '.-.',
    'S': '...',         's': '...',
    'T': '-',           't': '-',
    'U': '..-',         'u': '..-',
    'V': '...-',        'v': '...-',
    'W': '.--',         'w': '.--',
    'X': '-..-',        'x': '-..-',
    'Y': '-.--',        'y': '-.--',
    'Z': '--..',        'z': '--..',
    '0': '-----',       ',': '--..--',
    '1': '.----',       '.': '.-.-.-',
    '2': '..---',       '?': '..--..',
    '3': '...--',       ';': '-.-.-.',
    '4': '....-',       ':': '---...',
    '5': '.....',       "'": '.----.',
    '6': '-....',       '-': '-....-',
    '7': '--...',       '/': '-..-.',
    '8': '---..',       '(': '-.--.',
    '9': '----.',       ')': '-.--.-',
    ' ': ' ',           '+': '.-.-.',       '_': '..--.-',
    '@': '.--.-.',       '"': '.-..-.',      '“': '.-..-.',
    '”': '.-..-.',       '’': '.----.',
}

# 定型句カテゴリとボタンの定義 
"""
indexnum(int)をつけた辞書をsorted(phrases_dict.items())で取り出すことで
indexnumの順番でボタンの並びを固定する

"indexnum(int'key')": tuple'value'("buttonlabel", "value"), 
"""
PHRASE_CATEGORIES = {
    "基本定型句 (Basic Phrases)": {
        1: ("全局呼出符号\nCQ (3回)", "CQ CQ CQ"),
        2: ("個別呼出符号\nCP(3回)", "CP CP CP"),
        3: ("～から\nDE", "DE"),
        4: ("どうぞ\nPSE [K]", "PSE [K]"),
        5: ("さようなら\nE E", "E E"),
        6: ("Old Man\nOM", "OM"),
        7: ("Yung Lady\nYL", "YL"),
        8: ("よろしく\n73", "73"),
        9: ("指定局以外の応答を求めない\nKN", "KN"),
        10: ("受信\nR", "R"),
        11: ("受信最良\nRST 599", "RST 599"),
        12: ("受信最良の返答\n5NN", "5NN"),
        13: ("無音発信\nスペース", " "),
        # 14: (),
    },
    "特殊符号": {
        1: ("送信終了\n[AR]", "[AR]"),
        2: ("区切り\n[BT]", "[BT]"),
        3: ("ブレーク\n[BK]", "[BK]"),
        4: ("QSO終了\n[SK]", "[SK]"),
        5: ("発信開始（CT / KA）\n[CT]", "[CT]"),
        6: ("送信要求\n[K]", "[K]"),
        7: ("待て（Wait）\n[AS]", "[AS]"),
        # 8: ("", ""),
    },
    "Q符号 (Q-Signals)": {
        1: ("QRM\n(混信)", "QRM"),
        2: ("QRN\n(雑音)", "QRN"),
        3: ("QTH\n(発信場所)", "QTH"),
        4: ("QSL\n(受信証明確認)", "QSL"),
        5: ("QSO\n(対話交信)", "QSO"),
        6: ("QRV\n(準備OK)", "QRV"),
        7: ("QRT\n(送信中止)", "QRT"),
        # 8: ("", ""),
    },
    "一般的な略語 (Common Abbreviations)": {
        1: ("ES\n(and)", "ES"),
        2: ("TU\n(Thank you)", "TU"),
        3: ("HW\n(How copy?)", "HW"),
        4: ("NR\n(Number)", "NR"),
        5: ("GM\n(Good morning)", "GM"),
        6: ("GA\n(Good afternoon)", "GA"),
        7: ("GE\n(Good evening)", "GE"),
        8: ("GD\n(Good day)", "GD"),
        9: ("CU\n(See you)", "CU"),
        10: ("GL\n(Good luck)", "GL"),
        11: ("GN\n(Good night)", "GN"),
        12: ("PSE\n(Please)", "PSE"),
        13: ("FB\n(Fine Business)", "FB"),
        14: ("WX\n(Weather)", "WX"),
        15: ("BTR\n(Better)", "BTR"),
        16: ("DX\n(Distance)", "DX"),
        17: ("UR\n(Your)", "UR"),
        18: ("AGN\n(Again)", "AGN"),
        19: ("SRI\n(Sorry)", "SRI"),
        20: ("TKS\n(Thanks)", "TKS"),
        21: ("TNX\n(Thanks)", "TNX"),
        22: ("TRX\n(Transceiver)", "TRX"),
        23: ("PWR\n(Power)", "PWR"),
        24: ("CBA\n(Call Book Address)", "CBA"),
        # 26: ("", ""),
    }
}

# 電信定型文ボタンの定義
# template内の {my_callsign} / {their_callsign} / {my_state} / {my_city}
# は tk_main.py が実行時の入力欄の値で置換する。
# row / column は template_phrase_frame 内の grid セル位置。
TEMPLATE_PHRASE_BUTTONS = [
    {
        "label": "全局呼び出し（自局サイン付き）",
        "template": "CQ CQ CQ DE {my_callsign} {my_callsign} {my_callsign} PSE [K]",
        "row": 0,
        "column": 0,
    },
    {
        "label": "相手局への呼び出し応答（自局サイン付き）",
        "template": "{their_callsign} {their_callsign} DE {my_callsign} {my_callsign} [K]",
        "row": 0,
        "column": 1,
    },
    {
        "label": "相手局への了解応答（自局サイン付き）",
        "template": "R {their_callsign} DE {my_callsign}",
        "row": 0,
        "column": 2,
    },
    {
        "label": "（自局から貴局へ）おはようございますOMさん\nコールありがとうございます。[BT]",
        "template": "{their_callsign} DE {my_callsign} GM DR OM TNK FER UR CALL [BT]",
        "row": 0,
        "column": 3,
    },
    {
        "label": "貴局のRSTは最良 私の発信場所△△ 名前は▽▽",
        "template": "UR RST 599 ES QTH {my_state} {my_state} STATE {my_city} {my_city} CITY ES NAME {my_1stname} {my_1stname}",
        "row": 1,
        "column": 0,
    },
    {
        "label": "貴局はコピーできましたか？応答をどうぞ",
        "template": "HW? {their_callsign} DE {my_callsign} KN",
        "row": 1,
        "column": 1,
    },
    {
        "label": "おはようございますお相手さん\n（相手局所在地）からFBなレポートありがとうございます。[BT]",
        "template": "GM DR {their_1stname} SAN TKS FB REPT FM {their_city} CITY [BT]",
        "row": 1,
        "column": 2,
    },
    {
        "label": "貴局のRSTは最良（返礼）私の発信場所△△ 名前は▽▽",
        "template": "UR RST 5NN ES QTH {my_state} {my_state} STATE {my_city} {my_city} CITY ES NAME {my_1stname} {my_1stname}",
        "row": 1,
        "column": 3,
    },
    {
        "label": "[BT] お相手さん（相手局所在地）からFBなレポートありがとうございます。",
        "template": "[BT] DR {their_1stname} SAN TNX FB REPT FM {their_city} CITY,",
        "row": 2,
        "column": 0,
    },
    {
        "label": "こちらの天気は○○で気温は□□で＊＊体感です [BT]",
        "template": "WX HR IS {my_weather} ES TEMP ABT {my_temperature} VY {my_temperaturefeel} [BT]",
        "row": 2,
        "column": 1,
    },
    {
        "label": "QSLカードはJARL経由で交換頂けますか？応答をどうぞ",
        "template": "PSE QSL VIA JARL OK? {their_callsign} DE {my_callsign} KN",
        "row": 2,
        "column": 2,
    },
    {
        "label": "オールOKですお相手さん。",
        "template": "ALL OK {their_1stname} SAN,",
        "row": 2,
        "column": 3,
    },
    {
        "label": "こちらの天気は○○で風の体感は＊＊です。",
        "template": "WX HR {my_weather} ES {my_windfeel},",
        "row": 3,
        "column": 0,
    },
    {
        "label": "私のQSLカードは間違いなくJARL経由でお送りします。",
        "template": "MY QSL SURE VIA JARL",
        "row": 3,
        "column": 1,
    },
    {
        "label": "FBなファーストQSOありがとうございました、\nお相手さんまたお会いしましょう よろしく",
        "template": "TNX FB 1ST QSO, HPE CU AGN DR {their_1stname} SAN 73",
        "row": 3,
        "column": 2,
    },
    {
        "label": "（自局から貴局へ）通信完了、ありがとう",
        "template": "{their_callsign} DE {my_callsign} TU [SK]",
        "row": 3,
        "column": 3,
    },
    {
        "label": "（自局から貴局へ）FBなQSOありがとう\nよい一日をお過ごし下さいお相手さん よろしく",
        "template": "{their_callsign} DE {my_callsign} TNX FB QSO ES HVE A NICE DAY {their_1stname} SAN 73",
        "row": 4,
        "column": 0,
    },
    {
        "label": "送信終了（自局から貴局へ）\nありがとう 通信完了 さようなら",
        "template": "[AR] {their_callsign} DE {my_callsign} TU [SK] E E",
        "row": 4,
        "column": 1,
    },
    {
        "label": "パングラムテスト",
        "template": "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG 1234567890 [AR]",
        "row": 5,
        "column": 0,
    },
    {
        "label": "数字・記号テスト",
        "template": "TEST 01234 56789 [BT] AB/CD? EF, GH. IJK= [AR]",
        "row": 5,
        "column": 1,
    },
    {
        "label": "和文電信テスト1",
        "template": "[ホレ] ホンジツ ハ セイテン ナリ チヨウシ ハ イカガ デスカ [ラタ]",
        "row": 5,
        "column": 2,
    },
    {
        "label": "和文電信テスト2（いろは歌）",
        "template": "[ホレ] イロハニホヘト チリヌルヲ ワカヨタレソ ツネナラム ウヰノオクヤマ ケフコエテ アサキユメミシ ヱヒモセスン [ラタ]",
        "row": 5,
        "column": 3,
    },
    {
        "label": "和文電信テスト3（濁音・半濁音・数字・記号）",
        "template": "[ホレ] ガギグゲゴ パピプペポ （１２３４５） ６７８９０ ー 、 。 [ラタ]",
        "row": 6,
        "column": 0,
    },
    {
        "label": "和文電信テスト4（欧文から和文への切り替わり）",
        "sendable": False,
        "template": "{their_callsign} DE {my_callsign} UR RST 599 599 [BT] [ホレ] コンニチハ テンキ ハ アメ デス [ラタ] [K]",
        "row": 6,
        "column": 1,
    },
    {
        "label": "和文電信テスト5（欧文の中に和文を挟む）",
        "sendable": False,
        "template": "{their_callsign} DE {my_callsign} QTH IS [ホレ] ニイガタケン サドシ [ラタ] [BT] NAME IS [ホレ] ショウタ [ラタ] HW? [K]",
        "row": 6,
        "column": 2,
    },
    {
        "label": "和文電信テスト6（和文の中に欧文を挟む）",
        "sendable": False,
        "template": "[ホレ] リグ ハ [ラタ] IC-7300 [ホレ] アンテナ ハ [ラタ] 7MHZ [ホレ] ダイポール デス [ラタ] [BK]",
        "row": 6,
        "column": 3,
    },
    {
        "label": "和文電信テスト7（ストレステスト）",
        "sendable": False,
        "template": "TEST 123 [ホレ] テスト １２３ [ラタ] 456 [BT] [ホレ] ４５６ デス [ラタ] [AR]",
        "row": 7,
        "column": 0,
    },
]

# 天候・気温などの定型文用候補。表示値と電信文へ挿入する値を分けて管理する。
WEATHER_VALUES = [
    ("天候を選択", ""),
    ("晴れ", "SUNNY"),
    ("曇り", "CLOUDY"),
    ("雨", "RAINY"),
    ("雪", "SNOWY"),
    ("霧", "FOGGY"),
    ("強風", "WINDY"),
]

TEMPERATURE_VALUES = [("気温を選択", "")] + [
    ("{}°C".format(value), "{} C".format(value))
    for value in range(-10, 41)
]

TEMPERATURE_FEEL_VALUES = [
    ("体感を選択", ""),
    ("非常に暑い", "VERY HOT"),
    ("暑い", "HOT"),
    ("暖かい", "WARM"),
    ("快適", "MILD"),
    ("涼しい", "COOL"),
    ("寒い", "COLD"),
    ("非常に寒い", "VERY COLD"),
]

WIND_FEEL_VALUES = [
    ("風の体感を選択", ""),
    ("穏やか", "CALM"),
    ("そよ風", "LIGHT BREEZE"),
    ("風がある", "BREEZY"),
    ("強い風", "WINDY"),
    ("非常に強い風", "STRONG WIND"),
]

# 相手方のロケーション設定リスト
STATE_VALUES = [
    ("都道府県を選択", "None"), 
    ("北海道", "HOKKAIDO"), ("青森県", "AOMORI"), ("岩手県", "IWATE"), ("宮城県", "MIYAGI"), ("秋田県", "AKITA"),
    ("山形県", "YAMAGATA"), ("福島県", "FUKUSHIMA"), ("茨城県", "IBARAKI"), ("栃木県", "TOCHIGI"), ("群馬県", "GUNMA"),
    ("埼玉県", "SAITAMA"), ("千葉県", "CHIBA"), ("東京都", "TOKYO"), ("神奈川県", "KANAGAWA"), ("新潟県", "NIIGATA"),
    ("富山県", "TOYAMA"), ("石川県", "ISHIKAWA"), ("福井県", "FUKUI"), ("山梨県", "YAMANASHI"), ("長野県", "NAGANO"),
    ("岐阜県", "GIFU"), ("静岡県", "SHIZUOKA"), ("愛知県", "AICHI"), ("三重県", "MIE"), ("滋賀県", "SHIGA"),
    ("京都府", "KYOTO"), ("大阪府", "OSAKA"), ("兵庫県", "HYOGO"), ("奈良県", "NARA"), ("和歌山県", "WAKAYAMA"),
    ("鳥取県", "TOTTORI"), ("島根県", "SHIMANE"), ("岡山県", "OKAYAMA"), ("広島県", "HIROSHIMA"), ("山口県", "YAMAGUCHI"),
    ("徳島県", "TOKUSHIMA"), ("香川県", "KAGAWA"), ("愛媛県", "EHIME"), ("高知県", "KOCHI"), ("福岡県", "FUKUOKA"),
    ("佐賀県", "SAGA"), ("長崎県", "NAGASAKI"), ("熊本県", "KUMAMOTO"), ("大分県", "OITA"), ("宮崎県", "MIYAZAKI"),
    ("鹿児島県", "KAGOSHIMA"), ("沖縄県", "OKINAWA"),
]

CITY_VALUES = [
    ("市区町村を選択", "None"), 
    ("札幌市", "SAPPORO"), ("仙台市", "SENDAI"), ("さいたま市", "SAITAMA"), ("千葉市", "CHIBA"), ("横浜市", "YOKOHAMA"),
    ("川崎市", "KAWASAKI"), ("相模原市", "SAGAMIHARA"), ("新潟市", "NIIGATA"), ("静岡市", "SHIZUOKA"), ("浜松市", "HAMAMATSU"),
    ("名古屋市", "NAGOYA"), ("京都市", "KYOTO"), ("大阪市", "OSAKA"), ("堺市", "SAKAI"), ("神戸市", "KOBE"),
    ("岡山市", "OKAYAMA"), ("広島市", "HIROSHIMA"), ("北九州市", "KITAKYUSHU"), ("福岡市", "FUKUOKA"), ("熊本市", "KUMAMOTO"),
]