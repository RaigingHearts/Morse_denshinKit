# Morse Denshin Kit

モールス符号の送信（CLI／Tkinter GUI）と受信（Tkinterデコーダ）を行うWindows向けツールです。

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

## 起動

リポジトリのルートディレクトリから実行します。

### 送信CLI

```powershell
python morse_sound_generator\main.py
```

入力中に **Ctrl+J** を押すとメッセージ内へ改行を挿入し、Enterで送信します。改行はGUIと共通の規則でAAプロサインへ変換します。周波数は `-f`、出力デバイスは `-d` で指定できます。利用可能な出力デバイスは `-l` で一覧表示します。サンプルレートのナイキスト周波数以上など、無効な値は音声入力待ちに入る前に拒否します。

```powershell
python morse_sound_generator\main.py -f 882
```

### 送信GUI

```powershell
python morse_sound_generator\tk_main.py
```

改行ボタンで入力した行境界は送信時にAAプロサインへ変換します。音声出力デバイス欄で利用可能な出力先を選択でき、一覧の更新も可能です。再生中は入力欄・操作ボタン・デバイス選択を無効化し、再生完了後に操作を戻します。再生ワーカーからTkinterを直接操作せず、Queueを介してGUIスレッドで結果を反映します。

### 受信デコーダ

```powershell
python morse_decoader\main.py
```

受信GUIの入力デバイス欄で利用可能なマイクを選択でき、一覧の更新も可能です。「システム既定」を選ぶとOS／PortAudioの既定入力デバイスを使用します。選択したデバイスはストリーム生成時に明示的に指定します。音の長さはチャンクのサンプル数から算出し、OSのスレッドスケジューリング遅延の影響を避けます（時間分解能はチャンク境界単位です）。音声検出は起動時に従来の固定RMS閾値0.008を維持し、無音チャンクからノイズ床を推定した後はヒステリシス付きの適応閾値へ切り替えます。

## テスト

```powershell
python -m unittest discover -s tests -v
```

テストは標準ライブラリ中心で実行でき、実際の音声デバイスを必要としません。音声入出力はスタブ化し、符号化、タイミング、プレーヤーのライフサイクル、GUIワーカーの終了処理、デコーダコア、合成PCM信号のRMS判定を検証します。音声デバイスの列挙・GUI一覧更新・選択消失時のフォールバック・一覧取得失敗時のエラー通知もモックで検証します。

実際のスピーカー／マイクによる動作確認は自動テストとは別に実施してください。

## 仕様・検証資料

- `docs/morse-spec.md`: 共有モールス符号、送信タイミング、音声出力、受信解析コアの契約と未解決事項
- `docs/tk-playback-verification.md`: 送信GUIの自動テストと実機確認の区分
- `docs/audio-device-verification.md`: 現在のWindows 7環境でのデスクトップ音声→ステレオミキサー経由の送受信確認と、デバイス検証範囲

## 制約・未完了事項

- 適応検出の初期値は合成PCMテストに基づく暫定値です。起動時に固定閾値を超える背景ノイズが継続すると校正が完了しない場合があります。
- Windows 7／Python 3.8.10の182件テスト（ユーザー提供ログ）とGitHub Actions Run #236は成功しています。Realtek出力→Stereo Mixer入力（PortAudio index 2）の実音声経路で「TEST AA\nPSE K」を受信し、AAを改行として復号することも確認済みです。実マイク環境全般での短点／長点認識精度やノイズ耐性は未評価です。ユーザーはマイクデバイスを所有していないため、実マイク評価は実施対象外としてスキップします。デバイス一覧や選択結果は接続環境に依存します。
- 音声波形の位相連続化は実装済みですが、音の開始・終了にフェードを適用していません。クリックノイズの実機評価は未実施の既知制約です。現行のIssue #1完了判定を止める必須条件とはせず、必要性が確認された場合の別課題として扱います。
- 共通文字モデルは英字・数字と合意済み句読点に限定しています。括弧の共通採用・送信対応、およびAA以外のprosign採用一覧・入力表記・復号方針は未決定で、現行Issue #1では仕様を推測して追加しません。

## 旧サンプルと互換性上の名前

- `morse_sound_generator/sample.py` は `audiodev`／`aifc` を使う旧方式の独立サンプルです。現在の送信CLI／GUIや受信デコーダの起動経路では使用せず、現行仕様の定義元にもしていません。
- `morse_decoader` はディレクトリ名に綴り誤りを含みますが、既存の起動コマンド、import経路、テストがこの名前を参照しています。このIssueでは互換性を優先して改名せず、現行パスとして維持します。正しい綴りへの移行が必要な場合は、互換用エントリーポイントを含む別変更として扱います。

## 個人設定

自局の実運用コールサインは、無線局免許番号と一組のローカル設定として登録します。

- `morse_sound_generator/user_config.example.py` を `morse_sound_generator/user_config.py` にコピーして編集してください。
- `MY_STATION` に `callsign`、`name`、`license_number`、`verification_status` を設定します。`name` は自局のファーストネームで、定型文の `{my_1stname}` に使います。
- `verification_status` は `unverified`（未照合）、`verified`（公的な免許情報をユーザー自身が照合済み）、`synthetic`（テスト用架空データ）です。アプリはオンライン照合を行いません。
- `synthetic` の場合、免許番号は読み込み時に破棄します。架空データに実在しそうな免許番号を付与しないでください。
- コールサインだけ、または免許番号だけでは実在確認済みとして扱いません。`verified` には両方が必要です。
- 相手局は `THEIR_STATIONS` に `callsign`、`name`、任意の `state` / `city` を持つ辞書として登録できます。
- 名前の値は電信文に使うため、英字（A-Z）のファーストネームを登録してください。読み込み時に大文字へ正規化します。GUIでコールサインを選ぶと、名前と登録済みの所在地が自動補完されます。`name` は `{their_1stname}`、`city` は `{their_city}` に使います。
- 従来の文字列リスト `THEIR_CALLSIGN` も後方互換として読み込みますが、この形式では名前や所在地の自動補完はできません。`THEIR_STATIONS` が空の場合は旧形式へフォールバックし、構造化レコードが1件以上ある場合は新形式を優先します。
- `THEIR_STATIONS` / `THEIR_CALLSIGN` は表示用候補であり、免許情報との照合済みを意味しません。
- 天候・気温・体感・風の体感は送信GUIの候補リストから選択します。候補の表示名と電信文へ挿入する値は `morse_sound_generator/appconfig.py` の `WEATHER_VALUES` / `TEMPERATURE_VALUES` / `TEMPERATURE_FEEL_VALUES` / `WIND_FEEL_VALUES` で管理します。
- 必要なら `MY_STATION` の `state` / `city` にローカルQTH表示用の地域ラベルを設定できます。これは免許上の設置場所・常置場所の照合情報ではありません。共有の地域選択肢も従来どおり利用できます。
- 旧形式の `MY_CALLSIGN`、`MY_STATE`、`MY_CITY` は読み込みません。過去のGit履歴から値を移す処理も行いません。
- `user_config.py` は `.gitignore` 対象です。個人設定を含むためGitへ追加・コミットしないでください。
