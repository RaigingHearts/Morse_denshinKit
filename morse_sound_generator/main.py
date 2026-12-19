# morse_denshin\morse-sound-generator\main.py

import os
import sys
import math

# Make repository-level shared modules available when this file is run directly.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
import sounddevice as sd
import numpy as np
import time
import getopt
import msvcrt # Windows固有のキーボード入力を扱うためにインポート

from morse_common import UnsupportedMorseCharacter, encode_playback_sequence

# DAH should be three DOTs.
# Space between DOTs and DAHs should be one DOT.
# Space between two letters should be one DAH.
# Space between two words should be DOT DAH DAH.

# 基本となる単位時間 (ミリ秒)
DOT_DURATION_MS = 60  # 原文のDOT=30は非常に短いため、聞き取りやすいように調整しました
DAH_DURATION_MS = 3 * DOT_DURATION_MS

# オーディオ設定
SAMPLERATE = 44100  # サンプルレート (Hz)
FREQUENCY = 882  # トーンの周波数 (Hz) - 原文のOCTAVE=2に対応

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
    '8': '---..',       '(': '-.--.-',
    '9': '----.',       ')': '-.--.-',
    ' ': ' ',           '_': '..--.-',
}

# サイン波を生成するヘルパー関数
def generate_sine_wave(duration_ms, frequency, samplerate, amplitude=0.5):
    """
    指定された周波数、期間、振幅でサイン波のオーディオデータを生成します。

    Args:
        duration_ms (int): 波の期間 (ミリ秒)。
        frequency (int): 波の周波数 (Hz)。
        samplerate (int): サンプルレート (Hz)。
        amplitude (float): 振幅 (0.0 から 1.0 の間)。

    Returns:
        numpy.ndarray: サイン波のオーディオデータ。
    """
    duration_s = duration_ms / 1000.0
    t = np.linspace(0, duration_s, int(samplerate * duration_s), endpoint=False)
    wave = amplitude * np.sin(2 * np.pi * frequency * t)
    return wave.astype(np.float32)

# 無音を生成するヘルパー関数
def generate_silence(duration_ms, samplerate):
    """
    指定された期間の無音オーディオデータを生成します。

    Args:
        duration_ms (int): 無音の期間 (ミリ秒)。
        samplerate (int): サンプルレート (Hz)。

    Returns:
        numpy.ndarray: 無音のオーディオデータ。
    """
    duration_s = duration_ms / 1000.0
    return np.zeros(int(samplerate * duration_s), dtype=np.float32)

# モース信号を再生するクラス
class MorsePlayer:
    def __init__(self, samplerate, frequency):
        """
        モース信号を再生するためのプレーヤーを初期化します。

        Args:
            samplerate (int): オーディオサンプルレート (Hz)。
            frequency (int): 生成するトーンの周波数 (Hz)。
        """
        self.samplerate = samplerate
        self.frequency = frequency
        # OutputStreamのchannelsを1に設定し、データ型をfloat32に指定
        self.stream = sd.OutputStream(samplerate=self.samplerate, channels=1, dtype='float32')
        self.stream.start()

    def play_sine(self, duration_ms):
        """
        指定された期間のサイン波を再生します。

        Args:
            duration_ms (int): サイン波の期間 (ミリ秒)。
        """
        wave_data = generate_sine_wave(duration_ms, self.frequency, self.samplerate)
        # sounddeviceに渡す前に、データを(サンプル数, 1)の形状にリシェイプします
        self.stream.write(wave_data.reshape(-1, 1))

    def play_silence(self, duration_ms):
        """
        指定された期間の無音を再生します。

        Args:
            duration_ms (int): 無音の期間 (ミリ秒)。
        """
        silence_data = generate_silence(duration_ms, self.samplerate)
        # sounddeviceに渡す前に、データを(サンプル数, 1)の形状にリシェイプします
        self.stream.write(silence_data.reshape(-1, 1))

    def close(self):
        """
        オーディオストリームを閉じます。
        stream.stop() は、バッファ内のすべてのデータが再生されるまでブロックします。
        """
        self.stream.stop() # ここで再生が完了するまで待機
        self.stream.close()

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
            char_byte = msvcrt.getch() # キー入力を取得（エコーなし）
            
            # Ctrl+C (ASCII 0x03) を検出
            if char_byte == b'\x03':
                raise KeyboardInterrupt # Ctrl+Cが押されたらKeyboardInterruptを発生させる
            
            # Enterキーを検出 (ASCII 0x0D)
            if char_byte == b'\r':
                sys.stdout.write('\n') # 新しい行に移動
                sys.stdout.flush()
                break # 入力ループを抜ける
            
            # Backspaceキーを検出 (ASCII 0x08)
            if char_byte == b'\x08':
                if input_chars:
                    input_chars.pop()
                    sys.stdout.write('\b \b') # カーソルを戻し、文字を消去
                    sys.stdout.flush()
            else:
                # その他の文字を処理
                try:
                    char_decoded = char_byte.decode(sys.stdin.encoding)
                    sys.stdout.write(char_decoded) # 文字をコンソールに表示（エコー）
                    sys.stdout.flush()
                    input_chars.append(char_decoded)
                except UnicodeDecodeError:
                    # デコードエラーが発生した場合はスキップ（非ASCII文字など）
                    pass
        
        # CPUの過負荷を防ぐために短い時間スリープ
        time.sleep(0.01) # 10ミリ秒スリープして、他の処理（シグナルハンドリングなど）に機会を与える
    
    return "".join(input_chars)


# 文字列をモース符号に変換
def morse(line):
    """Convert text to the legacy playback sequence using the shared model."""
    return encode_playback_sequence(line)

# モース符号を再生
def play(morse_line, player):
    """
    モース符号の文字列を再生します。

    Args:
        morse_line (str): 再生するモース符号の文字列。
        player (MorsePlayer): オーディオ再生オブジェクト。
    """
    for i, c in enumerate(morse_line):
        if c == '.':
            player.play_sine(DOT_DURATION_MS)
            # ドットの後に短いポーズ
            if i < len(morse_line) - 1 and morse_line[i+1] not in ['-', '\001', ' ']:
                player.play_silence(DOT_DURATION_MS)
        elif c == '-':
            player.play_sine(DAH_DURATION_MS)
            # ダッシュの後に短いポーズ
            if i < len(morse_line) - 1 and morse_line[i+1] not in ['.', '\001', ' ']:
                player.play_silence(DOT_DURATION_MS)
        elif c == '\001': # 文字間の区切り
            player.play_silence(DAH_DURATION_MS - DOT_DURATION_MS) # DOT 1つ分はplay()の最後で処理されるため
        elif c == ' ': # 単語間の区切り
            player.play_silence(DAH_DURATION_MS * 4) # 単語間のスペース: DOT DAH DAH = 7 DOTs, 文字間のスペース(DAH)分を引く
        
        # 各エレメント（ドット、ダッシュ、文字間の区切り）の後にDOTの長さのポーズ
        if c != ' ': # 単語間のスペースの後には追加しない
             player.play_silence(DOT_DURATION_MS)

def main():
    """
    メイン関数：コマンドライン引数を処理し、モース信号を生成して再生します。
    """
    try:
        opts, args = getopt.getopt(sys.argv[1:], 'f:') # '-o'オプションは不要になったため削除
    except getopt.error as err:
        sys.stderr.write(f'使用法: {sys.argv[0]} [ -f frequency ]\n')
        sys.stderr.write(f'エラー: {err}\n')
        sys.exit(1)

    frequency = FREQUENCY # デフォルト周波数
    for o, a in opts:
        if o == '-f':
            try:
                frequency = int(a)
            except ValueError:
                sys.stderr.write(f'エラー: 周波数は整数でなければなりません: {a}\n')
                sys.exit(1)

    # ユーザーがプログラムを終了するまでループ
    try:
        while True:
            # カスタムのinterruptible_input関数を使用
            user_input = interruptible_input("モース信号に変換するテキストを入力してください (終了するにはCtrl+C): ")
            if not user_input:
                continue # 空行の場合はスキップ

            try:
                mline = morse(user_input)
            except UnsupportedMorseCharacter as error:
                sys.stderr.write("未対応文字のため送信できません: {}\n".format(error))
                continue

            # 各入力行ごとに新しいプレイヤーインスタンスを作成
            player = MorsePlayer(SAMPLERATE, frequency)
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
