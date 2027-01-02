# Morse Denshin Kit

モールス符号の送信（CLI／Tkinter GUI）と受信（Tkinterデコーダ）を行うWindows向けツールです。欧文とアマチュア和文を別の符号データ・プロファイルとして管理し、両者を一つの通信で組み合わせる欧文・和文複合電信に対応します。同一符号に複数の意味がある場合は受信候補を保持します。

## 動作環境

- Python 3.8.10
- NumPy 1.24.4
- sounddevice 0.5.2
- Tkinter（Python標準ライブラリ）
- 音声入出力デバイスとPortAudio対応環境

依存パッケージは `requirements.txt` に記載しています。

## セットアップ

```powershell
python -m pip install -r requirements.txt
```

## 送信

### 送信CLI

```powershell
python morse_sound_generator\\main.py
```

既定モードは欧文です。和文の通常数字を含むアマチュア和文連接モードと、和文数字略体を使うモードを明示的に選択できます。

```powershell
python morse_sound_generator\\main.py -m amateur-joined
python morse_sound_generator\\main.py -m wabun-abbreviated-numeric
python morse_sound_generator\\main.py -m composite
python morse_sound_generator\\main.py -m composite-abbreviated-numeric
```

`-m wabun` はアマチュア和文連接モードの互換エイリアスです。法令表モードではありません。`composite`（旧 `mixed` / `mixed-abbreviated-numeric` も互換対応）は欧文で開始し、明示的な `[ホレ]` で和文へ入り、`[ラタ]` で欧文へ戻る欧文・和文複合電信です。`[ラタ:訂正]` は同じラタ符号を送り、和文状態を維持します。

入力中に **Ctrl+J** を押すとメッセージ内へ改行を挿入し、Enterで送信します。改行はAAプロサインへ変換します。周波数は `-f`、出力デバイスは `-d` で指定できます。利用可能な出力デバイスは `-l` で一覧表示します。

### 送信GUI

```powershell
python morse_sound_generator\\tk_main.py
```

送信モードは「欧文」「和文（アマチュア連接）」「和文（数字略体）」に加え、「欧文・和文複合電信（アマチュア連接）」「欧文・和文複合電信（数字略体）」を選択できます。複合電信モードはメッセージ内の `[ホレ]`・`[ラタ]` に従って文字体系を切り替えます。通常の和文連接モードでは通常数字の符号を使用し、数字略体モードでは独立した略体数字符号を使用します。法令表は送信モードとして提供しません。

ひらがなは定義済みの規則でカタカナへ正規化し、小書き仮名は対応する大書き仮名へ変換します。濁音・半濁音は清音の符号と独立した濁点・半濁点符号を続けて送信します。未対応文字・不正な制御トークンは再生開始前に拒否します。

## 受信デコーダ

```powershell
python morse_decoader\\main.py
```

受信モードは「欧文」「和文（アマチュア連接）」「和文（数字略体）」です。法令表は実行時受信カタログ・候補生成に使用しません。

受信符号ごとに物理符号列・境界・候補集合を表示します。候補が複数ある場合は自動確定せず、利用者が候補を選択します。モードに応じて候補を絞り込みますが、絞り込み前の候補情報も保持します。候補がない符号は未解読として表示します。

入力デバイスの選択と一覧更新に対応し、「システム既定」ではOS／PortAudioの既定入力デバイスを使用します。音の長さはPCMサンプル位置から算出します。音声検出は起動時の固定閾値から無音時のノイズ床推定とヒステリシス付き適応閾値へ切り替えます。

## 符号体系と制御トークン

- アマチュア和文表、通常数字、和文数字略体は別のnamespace／profileとして管理します。
- `morse_wabun_legal.py` の法令表転記は法令・歴史資料として保存するアーカイブ専用データです。送信、受信、実行時プロファイル、受信候補生成には使用しません。
- `[ホレ]`・`[ラタ]` は角括弧付きの明示的なアプリケーション制御トークンです。`[DO]`・`[NJ]` はWabunモードで `[ホレ]` に正規化される入力別名です。裸の「ホレ」「ラタ」は通常の仮名列であり、裸の `DO` / `NJ` は連続制御信号へ変換しません。
- CW資料のオーバーライン付きプロサイン表記をUnicodeテキストで代替するため、`[BK]`、`[AR]` 等の角括弧表記を用います。これは一般的なCW資料の表記方法であり、アプリケーション独自のプロサイン体系ではありません。
- Kは単一文字 `-.-` であり、送信要求（送信招待）の手順的な用法も同じKを使います。`[K]` はその用法を明示する送信入力表記で、独立した連続プロサインや別の受信候補ではありません。受信側ではKとして保持し、送信要求の意味は交信文脈に基づいて解釈します。`[AR]`・`[HH]`・`[AA]` はそれぞれ別の信号意味を持ちます。`[BT]` は `=` と同じ符号で、受信表記は `=` に正規化します。
- `[BK]` はBとKの間に文字間隔を置かない連続プロサイン `-...-.-` として送信します。通常の `BK` は文字間隔付きのB・Kです。通常のBKも実交信ではBreakの意味で使われる場合があるため、符号の識別と文脈上の意味解釈は分離します。
- `[ホレ]`・`[ラタ]` はCW一般のオーバーライン付きプロサイン表記とは別に、本アプリケーションで定義した和文モード制御トークンです。
- `[KN]`・`[CL]` は連続送信形を明示する入力トークンです。裸の `KN`・`CL` は通常文字列として文字間隔を維持します。
- `[SN]`・`[VE]` はUnderstoodの別表記、`[VA]` はSK、`[KA]` はCTの別表記入力です。
- `[INT]` はInterrogatoryの明示入力です。
- `[SOS]` はプロサインではなく遭難信号の明示入力です。裸の `SOS` は通常の三文字として送信します。
- `[AA]` はアプリケーションの行末制御です。All Afterの意味で送る場合は `[AA_ALL_AFTER]` を使います。同じ物理符号でも意味を混同しません。
- `+` は `[AR]` と同じ連続AR信号として符号化します。
- Internationalモードでは括弧 `(` / `)` をITU割当てで送信します。和文モードの括弧は和文符号表に従います。
- InternationalモードではITU掲載のコロン、アポストロフィ、引用符、Commercial at、括弧を送信できます。`“`・`”` とASCII `"` は同じ引用符符号です。
- セミコロン `;` とアンダースコア `_` は旧CLI/GUIテーブル由来の非ITU拡張として送信できます。標準化済みの句読点とは区別します。

詳細は次の資料を参照してください。

- `docs/v2-design.md`: 2.x基本設計
- `docs/morse-spec.md`: 共有符号、送受信契約、受信候補と検証記録
- `docs/amateur-wabun-conventions.md`: アマチュア和文符号・運用制御
- `docs/eight-source-morse-crosscheck.md`: 8資料の和文48字・数字・記号・衝突照合
- `docs/amateur-numeric-conventions.md`: 通常数字
- `docs/amateur-wabun-abbreviated-numeric-conventions.md`: 和文数字略体
- `docs/control-token-conventions.md`: 制御トークンとprosign
- `docs/composite-telegraphy.md`: 欧文・和文複合電信の用語・送受信契約・状態遷移
- `docs/sender-inline-mode-switching.md`: 欧文・和文複合電信の送信入力と文中切替
- `docs/composite-telegraphy-hardware-verification.md`: 複合電信モードのWindows実機ループバック確認手順
- `docs/tk-playback-verification.md`: 送信GUIの自動テストと実機確認
- `docs/audio-device-verification.md`: Windows音声デバイスの検証範囲

## テスト

```powershell
python -m pytest -q
```

テストは実際の音声デバイスを必要としません。音声入出力はスタブ化し、符号化、候補解決、タイミング、プレーヤーのライフサイクル、GUIワーカー、デコーダコア、合成PCM信号の処理を検証します。実際のスピーカー／マイクによる動作確認は自動テストとは別に実施してください。

## 既知の制約

- 実マイク環境全般での短点／長点認識精度やノイズ耐性は評価済みではありません。
- 現在のWindows 7環境には代替の物理出力デバイスがないため、別デバイスへの切替実機試験は対象外です。デバイス選択・エラー経路は自動テストで検証します。
- 受信専用候補が存在することは、その文字・記号を送信できることを意味しません。
- 和文数字略体の符号根拠は、現時点で確認したアマチュア向け資料に限定されます。すべての地域・局で共通の運用であるとは主張しません。

## 個人設定

自局の実運用コールサインは、無線局免許番号と一組のローカル設定として登録します。

- `morse_sound_generator/user_config.example.py` を `morse_sound_generator/user_config.py` にコピーして編集してください。
- `MY_STATION` に `callsign`、`name`、`license_number`、`verification_status` を設定します。
- `verification_status` は `unverified`、`verified`、`synthetic` です。アプリはオンライン照合を行いません。
- `synthetic` の場合、免許番号は読み込み時に破棄します。
- `user_config.py` は `.gitignore` 対象です。個人設定をGitへ追加・コミットしないでください。
