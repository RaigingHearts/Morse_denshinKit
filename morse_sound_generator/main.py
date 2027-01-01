# morse_denshin\morse-sound-generator\main.py

import os
import sys

# Make repository-level shared modules available when this file is run directly.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
import time
import getopt
import msvcrt # Windows固有のキーボード入力を扱うためにインポート

from morse_common import UnsupportedMorseCharacter
from morse_wabun_text import AmbiguousWabunCharacter, UnsupportedWabunCharacter
from morse_encoding import (
    MODE_INTERNATIONAL,
    MODE_WABUN_AMATEUR_JOINED,
    MODE_WABUN_AMATEUR_ABBREVIATED_NUMERIC,
    MODE_MIXED_AMATEUR_JOINED,
    MODE_MIXED_WABUN_ABBREVIATED_NUMERIC,
    encode_playback_sequence,
)
from morse_timing import DEFAULT_DOT_DURATION_MS, play_sequence as play_timing_sequence
from morse_audio import (
    DEFAULT_FREQUENCY,
    DEFAULT_SAMPLERATE,
    MorsePlayer,
    validate_audio_settings,
)
from morse_audio_devices import format_device_label, query_audio_devices

# DAH should be three DOTs.
# Space between DOTs and DAHs should be one DOT.
# Space between two letters should be one DAH.
# Space between two words should be DOT DAH DAH.

# 基本となる単位時間 (ミリ秒)
DOT_DURATION_MS = DEFAULT_DOT_DURATION_MS
DAH_DURATION_MS = 3 * DOT_DURATION_MS

# オーディオ設定
SAMPLERATE = DEFAULT_SAMPLERATE  # サンプルレート (Hz)
FREQUENCY = DEFAULT_FREQUENCY  # トーンの周波数 (Hz)

# モース信号の文字マッピング
morsetab = {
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

# Windows環境でCtrl+Cを検出できるようにするカスタム入力関数
def interruptible_input(prompt):
    """
    Windows上でKeyboardInterruptをサポートするinput関数の代替。
    msvcrtモジュールを使用してキーボード入力を直接監視し、
    Ctrl+Cが押されたときにKeyboardInterruptを発生させます。
    """
    sys.stdout.write(prompt)
    sys.stdout.flush()
    
    input_chars = []
    while True:
        # キーボードイベントが利用可能かチェック
        if msvcrt.kbhit():
            character = msvcrt.getwch() # Unicode文字を1文字取得（エコーなし）
            
            # Ctrl+C (U+0003) を検出
            if character == '\x03':
                raise KeyboardInterrupt # Ctrl+Cが押されたらKeyboardInterruptを発生させる
            
            # Enterキーは入力メッセージを確定する。
            if character == '\r':
                sys.stdout.write('\n')
                sys.stdout.flush()
                break

            # Ctrl+J (LF) は入力中のメッセージへ改行を挿入する。
            if character == '\n':
                input_chars.append('\n')
                sys.stdout.write('\n')
                sys.stdout.flush()
                continue

            # Backspaceキーを検出 (U+0008)
            if character == '\x08':
                if input_chars:
                    input_chars.pop()
                    sys.stdout.write('\b \b') # カーソルを戻し、文字を消去
                    sys.stdout.flush()
            else:
                # getwch() はUnicode文字を返すため、バイト単位の再デコードは行わない。
                sys.stdout.write(character) # 文字をコンソールに表示（エコー）
                sys.stdout.flush()
                input_chars.append(character)
        
        # CPUの過負荷を防ぐために短い時間スリープ
        time.sleep(0.01) # 10ミリ秒スリープして、他の処理（シグナルハンドリングなど）に機会を与える
    
    return "".join(input_chars)


# 文字列をモース符号に変換
def morse(line, mode=MODE_INTERNATIONAL):
    """Convert text to the selected Morse playback sequence."""
    return encode_playback_sequence(line, mode)

# モース符号を再生
def play(morse_line, player):
    """Play a Morse sequence using the shared timing contract."""
    play_timing_sequence(morse_line, player, DOT_DURATION_MS)

def main():
    """
    メイン関数：コマンドライン引数を処理し、モース信号を生成して再生します。
    """
    try:
        opts, args = getopt.getopt(sys.argv[1:], 'f:d:lm:')
    except getopt.error as err:
        sys.stderr.write(f'使用法: {sys.argv[0]} [ -f frequency ] [ -d device ] [ -l ] [ -m international|amateur-joined|wabun-abbreviated-numeric|mixed|mixed-abbreviated-numeric ]\n')
        sys.stderr.write(f'エラー: {err}\n')
        sys.exit(1)

    frequency = FREQUENCY # デフォルト周波数
    selected_device = None
    list_devices = False
    mode = MODE_INTERNATIONAL
    for option, argument in opts:
        if option == "-f":
            try:
                frequency = int(argument)
            except ValueError:
                sys.stderr.write("エラー: 周波数は整数でなければなりません: {}\n".format(argument))
                sys.exit(1)
        elif option == "-d":
            try:
                selected_device = int(argument)
                if selected_device < 0:
                    raise ValueError()
            except ValueError:
                sys.stderr.write("エラー: デバイス番号が不正です: {}\n".format(argument))
                sys.exit(1)
        elif option == "-l":
            list_devices = True
        elif option == "-m":
            mode_name = argument.strip().lower()
            if mode_name == "international":
                mode = MODE_INTERNATIONAL
            elif mode_name in ("wabun-abbreviated", "wabun-abbreviated-numeric", "amateur-wabun-abbreviated-numeric"):
                mode = MODE_WABUN_AMATEUR_ABBREVIATED_NUMERIC
            elif mode_name in ("wabun", "amateur", "amateur-joined", "wabun-amateur"):
                mode = MODE_WABUN_AMATEUR_JOINED
            elif mode_name in ("mixed", "mixed-amateur-joined"):
                mode = MODE_MIXED_AMATEUR_JOINED
            elif mode_name in ("mixed-abbreviated-numeric", "mixed-wabun-abbreviated-numeric"):
                mode = MODE_MIXED_WABUN_ABBREVIATED_NUMERIC
            else:
                sys.stderr.write(
                    "エラー: モードは international、amateur-joined、wabun-abbreviated-numeric、mixed、mixed-abbreviated-numeric のいずれかを指定してください: {}\n".format(argument)
                )
                sys.exit(1)

    if list_devices:
        try:
            devices = query_audio_devices("output")
        except Exception as error:
            sys.stderr.write("エラー: 出力デバイス一覧を取得できません: {}\n".format(error))
            sys.exit(1)
        for device in devices:
            print(format_device_label(device))
        if not devices:
            print("利用可能な出力デバイスがありません。")
        return

    if selected_device is not None:
        try:
            devices = query_audio_devices("output")
            available_indices = [device["index"] for device in devices]
            if selected_device not in available_indices:
                raise ValueError("出力可能なデバイス一覧に存在しません。")
        except Exception as error:
            sys.stderr.write("エラー: 出力デバイスを選択できません: {}\n".format(error))
            sys.exit(1)

    try:
        validate_audio_settings(SAMPLERATE, frequency)
    except (TypeError, ValueError) as error:
        sys.stderr.write("エラー: 音声設定が不正です: {}\n".format(error))
        sys.exit(1)

    # ユーザーがプログラムを終了するまでループ
    try:
        while True:
            # カスタムのinterruptible_input関数を使用
            user_input = interruptible_input(
                "モース信号に変換するテキストを入力してください "
                "(改行: Ctrl+J / 送信: Enter / 終了: Ctrl+C): "
            )
            if not user_input:
                continue # 空行の場合はスキップ

            try:
                mline = morse(user_input, mode)
            except (
                UnsupportedMorseCharacter,
                UnsupportedWabunCharacter,
                AmbiguousWabunCharacter,
            ) as error:
                sys.stderr.write(
                    "未対応または曖昧な文字のため送信できません: {}\n".format(error)
                )
                continue

            # 各入力行ごとに新しいプレイヤーインスタンスを作成
            player = MorsePlayer(SAMPLERATE, frequency, device=selected_device)
            try:
                play(mline, player)
            finally:
                player.close() # 再生が完了するまでブロックし、ストリームを閉じる
            
    except KeyboardInterrupt:
        # Ctrl+Cが押されたらループを終了
        print("\nプログラムを終了します。")
    except Exception as e:
        # その他の予期せぬエラーをキャッチ
        sys.stderr.write(f"再生中にエラーが発生しました: {e}\n")
    # finally ブロックは不要、Ctrl+Cで終了するとクリーンアップされる
    # プログラムが正常終了した場合も、各 player.close() でリソースが解放される

if __name__ == '__main__':
    main()
