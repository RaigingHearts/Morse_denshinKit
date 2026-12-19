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

入力中に **Ctrl+J** を押すとメッセージ内へ改行を挿入し、Enterで送信します。改行はGUIと共通の規則でAAプロサインへ変換します。周波数を変更する場合は `-f` を指定します。サンプルレートのナイキスト周波数以上など、無効な値は音声入力待ちに入る前に拒否します。

```powershell
python morse_sound_generator\main.py -f 882
```

### 送信GUI

```powershell
python morse_sound_generator\tk_main.py
```

改行ボタンで入力した行境界は送信時にAAプロサインへ変換します。再生中は入力欄・操作ボタンを無効化し、再生完了後に操作を戻します。再生ワーカーからTkinterを直接操作せず、Queueを介してGUIスレッドで結果を反映します。

### 受信デコーダ

```powershell
python morse_decoader\main.py
```

受信には現在、PortAudio入力デバイス番号2を暫定指定しています。デバイス番号はPCごとに異なるため、別環境では `morse_decoader/main.py` の `INPUT_DEVICE_INDEX` を確認してください。GUIからのデバイス選択UIは未実装です。音の長さはチャンクのサンプル数から算出し、OSのスレッドスケジューリング遅延の影響を避けます（時間分解能はチャンク境界単位です）。RMS閾値は固定値であり、環境ノイズやマイク感度に合わせた自動調整は未実装です。

## テスト

```powershell
python -m unittest discover -s tests -v
```

テストは標準ライブラリ中心で実行でき、実際の音声デバイスを必要としません。音声入出力はスタブ化し、符号化、タイミング、プレーヤーのライフサイクル、GUIワーカーの終了処理、デコーダコア、合成PCM信号のRMS判定を検証します。

実際のスピーカー／マイクによる動作確認は自動テストとは別に実施してください。

## 仕様・検証資料

- `docs/morse-spec.md`: 共有モールス符号、送信タイミング、音声出力、受信解析コアの契約と未解決事項
- `docs/tk-playback-verification.md`: 送信GUIの自動テストと実機確認の区分

## 制約・未完了事項

- 受信デコーダのRMS閾値は現在0.008固定です。
- 入力オーバーフロー時の部分符号排出と再同期は実装済みですが、実マイクでの挙動確認が必要です。
- ノイズ床推定、入力デバイス選択UI、実マイクでの短点／長点認識精度は追加検証が必要です。
- 音声波形の位相連続化は実装済みですが、音の開始・終了にフェードを適用していません。クリックノイズの有無は実機で評価してください。