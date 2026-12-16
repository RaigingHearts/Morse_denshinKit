import tkinter as tk
import tkinter.scrolledtext as scrolledtext
import sounddevice as sd
import numpy as np
import queue
import threading
import time
import collections # For deque

# --- モールス符号定義 ---
MORSE_CODE_DICT = {
    'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.',
    'G': '--.', 'H': '....', 'I': '..', 'J': '.---', 'K': '-.-', 'L': '.-..',
    'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.',
    'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-',
    'Y': '-.--', 'Z': '--..',
    '1': '.----', '2': '..---', '3': '...--', '4': '....-', '5': '.....',
    '6': '-....', '7': '--...', '8': '---..', '9': '----.', '0': '-----',
    ',': '--..--', '.': '.-.-.-', '?': '..--..', '/': '-..-.', '-': '-....-',
    '(': '-.--.', ')': '-.--.-', '=': '-...-', '+': '.-.-.', '@': '.--.-.',
    # よく使われる略号など (必要に応じて追加)
    # 'AR': '.-.-.', # End of message
    # 'AS': '.-...', # Wait
    # 'K': '-.-',   # Go ahead
    # 'SK': '...-.-' # End of contact (Silent Key)
}
# 逆引き辞書: デコード用
REVERSE_MORSE_CODE_DICT = {v: k for k, v in MORSE_CODE_DICT.items()}

# --- 定数 ---
# オーディオ設定 (環境に合わせて調整)
SAMPLE_RATE = 44100       # サンプリングレート (Hz)
CHUNK_SIZE = 1024         # 一度に処理するサンプル数 (小さいほど低遅延)
RMS_THRESHOLD = 0.008     # 音の有無を判断するRMS閾値 (重要: マイク感度や環境で調整)
# RMS_THRESHOLD = 0.02     # 高めの設定例 (ノイズが多い場合)

# タイミング設定 (自動調整されるが、初期値と境界が必要)
INITIAL_DIT_DURATION = 0.08 # 初期短点長 (秒) - 約15WPM相当
MIN_DIT_DURATION = 0.020    # 最小短点長 (秒) - 約60WPM
MAX_DIT_DURATION = 0.200    # 最大短点長 (秒) - 約6WPM
ADAPTIVE_HISTORY_SIZE = 15  # タイミング適応に使う履歴のサイズ

# タイミング係数 (標準的な比率: Dit=1, Dash=3, IntraCharGap=1, InterCharGap=3, WordGap=7)
# 多少の揺らぎを許容するように設定
DASH_FACTOR_MIN = 2.0       # これ * dit_duration より長ければ Dash
INTER_CHAR_GAP_FACTOR_MIN = 2.0 # これ * dit_duration より長ければ文字間ギャップ
WORD_GAP_FACTOR_MIN = 5.0   # これ * dit_duration より長ければ単語間ギャップ
INTRA_CHAR_GAP_FACTOR_MAX = 1.8 # これ * dit_duration より短ければ短点間ギャップ

# --- アプリケーションクラス ---
class MorseDecoderApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("モールス信号デコーダー")
        self.geometry("600x400")

        # 状態変数
        self.is_decoding = False
        self.audio_thread = None
        self.stop_event = threading.Event()
        self.output_queue = queue.Queue()

        # モールス解析用変数
        self.current_sequence = ""
        self.dit_duration = INITIAL_DIT_DURATION
        # 適応的タイミングのための履歴 (dequeを使うと効率的)
        self.recent_dit_durations = collections.deque(maxlen=ADAPTIVE_HISTORY_SIZE)
        self.recent_intra_char_gap_durations = collections.deque(maxlen=ADAPTIVE_HISTORY_SIZE)

        sd.default.device = 2

        # GUIのセットアップ
        self.setup_gui()

        # デバイス情報の表示 (デバッグ用)
        try:
            print("利用可能なオーディオデバイス:")
            print(sd.query_devices())
            print(f"デフォルト入力デバイス: {sd.query_devices(kind='input')}")
            # 特定のデバイスを使いたい場合 (インデックス番号や名前の一部で指定)
            # sd.default.device = 1 # 例: デバイス番号1を使う
        except Exception as e:
            print(f"オーディオデバイスの取得に失敗しました: {e}")
            tk.messagebox.showerror("エラー", f"オーディオデバイスの初期化に失敗しました。\nマイクが接続されているか確認してください。\n{e}")


    def setup_gui(self):
        # 上部フレーム (ボタンとステータス)
        top_frame = tk.Frame(self)
        top_frame.pack(pady=10, fill=tk.X)

        self.start_button = tk.Button(top_frame, text="デコード開始", command=self.start_decoding, width=15)
        self.start_button.pack(side=tk.LEFT, padx=10)

        self.stop_button = tk.Button(top_frame, text="デコード停止", command=self.stop_decoding, state=tk.DISABLED, width=15)
        self.stop_button.pack(side=tk.LEFT, padx=10)

        self.status_label = tk.Label(top_frame, text="状態: 待機中 | 短点長: --- ms", width=30)
        self.status_label.pack(side=tk.LEFT, padx=10)

        # テキスト表示エリア (スクロール付き)
        self.text_area = scrolledtext.ScrolledText(self, wrap=tk.WORD, height=15, width=70)
        self.text_area.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        self.text_area.insert(tk.END, "ここにデコード結果が表示されます。\n")
        self.text_area.config(state=tk.DISABLED) # 初期状態では編集不可

    def update_status_label(self):
        status_text = "状態: デコード中" if self.is_decoding else "状態: 停止中"
        dit_ms = int(self.dit_duration * 1000)
        wpm = int(1200 / dit_ms) if dit_ms > 0 else 0 # WPM = 1200 / Dit(ms) (PARIS基準)
        self.status_label.config(text=f"{status_text} | 短点長: {dit_ms} ms ({wpm} WPM)")


    def start_decoding(self):
        if self.is_decoding:
            return

        # マイクが利用可能か確認
        try:
            # ダミーのストリームを開いてテスト
            with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, blocksize=CHUNK_SIZE, dtype='float32'):
                pass
        except Exception as e:
            print(f"マイクのオープンに失敗: {e}")
            tk.messagebox.showerror("エラー", f"マイクのオープンに失敗しました。\nマイク設定を確認してください。\n{e}")
            return

        self.is_decoding = True
        self.stop_event.clear()
        self.text_area.config(state=tk.NORMAL) # テキストエリアを有効化
        self.text_area.insert(tk.END, "--- デコード開始 ---\n")
        self.text_area.config(state=tk.DISABLED) # 再度無効化
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)

        # 状態リセット
        self.current_sequence = ""
        self.dit_duration = INITIAL_DIT_DURATION
        self.recent_dit_durations.clear()
        self.recent_intra_char_gap_durations.clear()

        self.update_status_label()

        # オーディオ処理スレッドを開始
        self.audio_thread = threading.Thread(target=self.process_audio, daemon=True)
        self.audio_thread.start()

        # キューの監視を開始
        self.check_queue()

    def stop_decoding(self):
        if not self.is_decoding:
            return

        self.stop_event.set() # スレッドに停止を通知

        # スレッドが終了するのを少し待つ (オプション)
        if self.audio_thread:
             self.audio_thread.join(timeout=0.5) # 0.5秒待つ

        self.is_decoding = False
        self.audio_thread = None

        # GUI更新 (stop_eventをセットした後に行う)
        self.text_area.config(state=tk.NORMAL)
         # 最後のシーケンスが残っていればデコード試行
        if self.current_sequence:
            decoded_char = REVERSE_MORSE_CODE_DICT.get(self.current_sequence, f'[{self.current_sequence}]?') # 不明なシーケンスは括弧表示
            self.output_queue.put(decoded_char)
            self.current_sequence = "" # Reset sequence
        self.text_area.insert(tk.END, "\n--- デコード停止 ---\n")
        self.text_area.see(tk.END) # スクロール
        self.text_area.config(state=tk.DISABLED)
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.update_status_label()


    def process_audio(self):
        """オーディオ入力を処理し、モールス信号要素を解析するスレッド関数"""
        state = "SILENCE" # 現在の状態 (SOUND or SILENCE)
        event_start_time = time.monotonic() # イベント開始時間 (単調増加時間を使用)
        last_activity_time = event_start_time

        try:
            # マイクからの入力ストリームを開く
            # callback=None で手動で read する
            with sd.InputStream(samplerate=SAMPLE_RATE,
                                channels=1,
                                blocksize=CHUNK_SIZE,
                                dtype='float32') as stream:

                print("オーディオストリーム開始")
                while not self.stop_event.is_set():
                    # オーディオチャンクを読み込む
                    audio_chunk, overflowed = stream.read(CHUNK_SIZE)
                    if overflowed:
                        print("警告: オーディオ入力がオーバーフローしました")

                    # RMS（二乗平均平方根）を計算して音量を判断
                    rms = np.sqrt(np.mean(audio_chunk**2))
                    current_time = time.monotonic()
                    is_loud = rms > RMS_THRESHOLD

                    # 状態遷移と持続時間測定
                    if state == "SILENCE":
                        if is_loud: # SILENCE -> SOUND
                            silence_duration = current_time - event_start_time
                            # print(f"Silence: {silence_duration:.3f}s") # Debug
                            self.process_silence_gap(silence_duration)
                            state = "SOUND"
                            event_start_time = current_time
                            last_activity_time = current_time
                        else:
                            # 無音状態が長く続いた場合のタイムアウト処理
                             silence_duration = current_time - last_activity_time
                             # 例: 5秒以上何もアクティビティがなければシーケンスリセット
                             if silence_duration > 5.0 and self.current_sequence:
                                 print("タイムアウト: 長時間無音のためシーケンスリセット")
                                 # 残っているシーケンスを不明文字として処理
                                 decoded_char = REVERSE_MORSE_CODE_DICT.get(self.current_sequence, f'[{self.current_sequence}]?')
                                 self.output_queue.put(decoded_char + "?\n") # タイムアウトを示す
                                 self.current_sequence = ""
                                 last_activity_time = current_time # タイムアウト時間を更新


                    elif state == "SOUND":
                        if not is_loud: # SOUND -> SILENCE
                            sound_duration = current_time - event_start_time
                            # print(f"Sound: {sound_duration:.3f}s") # Debug
                            self.process_sound_element(sound_duration)
                            state = "SILENCE"
                            event_start_time = current_time
                            last_activity_time = current_time
                        else:
                             last_activity_time = current_time # 音が続いている間も更新


        except sd.PortAudioError as pae:
             print(f"PortAudioエラー: {pae}")
             self.output_queue.put(f"\nオーディオエラー: {pae}\nマイクが抜かれた可能性があります。\n")
             # エラー発生時は自動的に停止処理を試みる
             self.after(0, self.stop_decoding) # GUIスレッドで stop_decoding を呼ぶ
        except Exception as e:
            print(f"オーディオ処理中に予期せぬエラー: {e}")
            import traceback
            traceback.print_exc() # 詳細なエラーを出力
            self.output_queue.put(f"\n予期せぬエラー: {e}\n")
            self.after(0, self.stop_decoding) # GUIスレッドで stop_decoding を呼ぶ
        finally:
             print("オーディオストリーム終了")
             # スレッド終了時に明示的に停止状態にする（stop_decodingが呼ばれなかった場合）
             if self.is_decoding:
                 self.after(0, self.stop_decoding)


    def update_adaptive_timing(self):
        """履歴に基づいて dit_duration を更新する"""
        valid_dits = [d for d in self.recent_dit_durations if MIN_DIT_DURATION < d < MAX_DIT_DURATION]
        valid_gaps = [g for g in self.recent_intra_char_gap_durations if MIN_DIT_DURATION/2 < g < MAX_DIT_DURATION*1.5] # ギャップは少し広い範囲で

        if not valid_dits and not valid_gaps:
            return # 更新するデータがない

        # Ditの平均とギャップの平均から推定 (ギャップはDitとほぼ同じ長さと仮定)
        estimated_dit = self.dit_duration # 現在値で初期化
        if valid_dits:
             estimated_dit = np.mean(valid_dits)
        if valid_gaps:
             # Ditとギャップの両方がある場合、重みをつけて平均化
             if valid_dits:
                  estimated_dit = (estimated_dit + np.mean(valid_gaps)) / 2
             else: # ギャップ情報しかない場合
                  estimated_dit = np.mean(valid_gaps)

        # 急激な変化を避けるために平滑化 (単純な移動平均のような効果)
        # new_dit = self.dit_duration * 0.8 + estimated_dit * 0.2 # 古い値に重み
        new_dit = estimated_dit # シンプルに推定値を使う (履歴があるので平滑化はされているはず)

        # 最小値・最大値の範囲内に収める
        self.dit_duration = np.clip(new_dit, MIN_DIT_DURATION, MAX_DIT_DURATION)
        # print(f"Updated Dit Duration: {self.dit_duration:.4f}") # Debug
        # GUIのステータスラベルを更新 (メインスレッドで行う必要あり)
        self.after(0, self.update_status_label)


    def process_sound_element(self, duration):
        """検出された音の要素（短点または長点）を処理する"""
        # 無視するほど短い音はノイズとみなす
        if duration < MIN_DIT_DURATION / 2:
            # print(f"  -> Noise burst ignored ({duration:.3f}s)")
            return

        # 短点か長点かを判断
        if duration > self.dit_duration * DASH_FACTOR_MIN:
            self.current_sequence += "-"
            # print("  -> Dash")
        else:
            self.current_sequence += "."
            # print("  -> Dit")
            # 短点の場合のみ、適応的タイミングの履歴に追加
            self.recent_dit_durations.append(duration)
            # 履歴が溜まったらタイミングを更新
            if len(self.recent_dit_durations) >= ADAPTIVE_HISTORY_SIZE / 2: # ある程度溜まったら更新
                 self.update_adaptive_timing()

    def process_silence_gap(self, duration):
        """検出された無音の要素（要素間、文字間、単語間）を処理する"""
        # 無視するほど短い無音は無視
        if duration < MIN_DIT_DURATION / 3:
             # print(f"  -> Short gap ignored ({duration:.3f}s)")
             return

        # 現在のシーケンスがない場合は、ギャップ処理は不要 (単なる無音区間)
        if not self.current_sequence:
             # print(f"  -> Initial silence ({duration:.3f}s)")
             return

        # 各ギャップの閾値を計算
        inter_char_gap_threshold = self.dit_duration * INTER_CHAR_GAP_FACTOR_MIN
        word_gap_threshold = self.dit_duration * WORD_GAP_FACTOR_MIN

        # print(f"  Gap thresholds: Char={inter_char_gap_threshold:.3f}, Word={word_gap_threshold:.3f}") # Debug

        decoded_char = '?' # デフォルトは不明文字

        if duration >= word_gap_threshold:
            # --- 単語間のギャップ ---
            decoded_char = REVERSE_MORSE_CODE_DICT.get(self.current_sequence, f'[{self.current_sequence}]?')
            # print(f"    -> Word Gap -> Decode '{self.current_sequence}' as '{decoded_char}', add SPACE")
            self.output_queue.put(decoded_char + " ")
            self.current_sequence = "" # シーケンスリセット
            # 単語間ギャップはタイミング推定には使わないことが多い

        elif duration >= inter_char_gap_threshold:
            # --- 文字間のギャップ ---
            decoded_char = REVERSE_MORSE_CODE_DICT.get(self.current_sequence, f'[{self.current_sequence}]?')
            # print(f"    -> Char Gap -> Decode '{self.current_sequence}' as '{decoded_char}'")
            self.output_queue.put(decoded_char)
            self.current_sequence = "" # シーケンスリセット
            # 文字間ギャップもタイミング推定に使える場合がある（Ditの約3倍）
            # self.recent_intra_char_gap_durations.append(duration / 3.0) # 3で割ってDit相当にする？ 複雑なので一旦保留

        else: # duration < inter_char_gap_threshold
            # --- 短点/長点間のギャップ ---
            # print(f"    -> Intra-character Gap ({duration:.3f}s)")
            # このギャップは、適応的タイミングの重要な情報源 (Ditとほぼ同じ長さ)
            if duration > MIN_DIT_DURATION / 2: # 短すぎるギャップは除外
                self.recent_intra_char_gap_durations.append(duration)
                if len(self.recent_intra_char_gap_durations) >= ADAPTIVE_HISTORY_SIZE / 2:
                    self.update_adaptive_timing()
            # このギャップでは current_sequence はリセットしない


    def check_queue(self):
        """出力キューをチェックして、テキストエリアを更新する"""
        try:
            while True: # キューにある全てのメッセージを処理
                message = self.output_queue.get_nowait()
                self.text_area.config(state=tk.NORMAL)
                self.text_area.insert(tk.END, message)
                self.text_area.see(tk.END) # 自動スクロール
                self.text_area.config(state=tk.DISABLED)
        except queue.Empty:
            pass # キューが空なら何もしない

        # デコード中であれば、再度この関数をスケジュールする
        if self.is_decoding:
            self.after(100, self.check_queue) # 100ミリ秒後に再度チェック

    def on_closing(self):
        """ウィンドウが閉じられるときの処理"""
        if self.is_decoding:
            self.stop_decoding()
        self.destroy()

# --- メイン処理 ---
if __name__ == "__main__":
    # 必要なライブラリがインストールされているか確認 (なければpip install ...)
    try:
        import sounddevice
        import numpy
        import collections
    except ImportError as e:
         print(f"エラー: 必要なライブラリが見つかりません。({e})")
         print("次のコマンドでインストールしてください:")
         print("pip install sounddevice numpy")
         exit()

    app = MorseDecoderApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing) # 閉じるボタンの処理
    app.mainloop()