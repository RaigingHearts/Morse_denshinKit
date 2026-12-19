# morse_denshin\morse-sound-generator\tk_main.py

import math
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

# Support both direct-script execution and package execution. When this file is
# run directly, Python starts with morse_sound_generator/ on sys.path; add the
# repository root so shared modules and package imports resolve consistently.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import numpy as np
import sounddevice as sd

from morse_sound_generator import appconfig
from morse_common import encode_playback_sequence

# --- モールス信号生成のための定数とマッピング ---
# DAHは3つのDOTの長さ。
# DOTs間のスペースは1 DOTの長さ。
# 文字間のスペースは1 DAHの長さ。
# 単語間のスペースはDOT DAH DAHの長さ。

# 基本となる単位時間 (ミリ秒)
DOT_DURATION_MS = 60  # （デフォルト60ミリ秒）聞き取りやすいように調整しました
DAH_DURATION_MS = 3 * DOT_DURATION_MS

# オーディオ設定
SAMPLERATE = 44100  # サンプルレート (Hz)（デフォルト44100Hz）
FREQUENCY = 882  # トーンの周波数 (Hz)（デフォルト882Hz）

# --- モールス信号生成のためのヘルパー関数とクラス ---

def generate_sine_wave(duration_ms, frequency, samplerate, amplitude=0.5):
    """
    指定された周波数、期間、振幅でサイン波のオーディオデータを生成します。
    """
    duration_s = duration_ms / 1000.0
    t = np.linspace(0, duration_s, int(samplerate * duration_s), endpoint=False)
    wave = amplitude * np.sin(2 * np.pi * frequency * t)
    return wave.astype(np.float32)

def generate_silence(duration_ms, samplerate):
    """
    指定された期間の無音オーディオデータを生成します。
    """
    duration_s = duration_ms / 1000.0
    return np.zeros(int(samplerate * duration_s), dtype=np.float32)

class MorsePlayer:
    def __init__(self, samplerate, frequency):
        """
        モールス信号を再生するためのプレーヤーを初期化します。
        """
        self.samplerate = samplerate
        self.frequency = frequency
        self.stream = sd.OutputStream(samplerate=self.samplerate, channels=1, dtype='float32')
        self.stream.start()

    def play_sine(self, duration_ms):
        """
        指定された期間のサイン波を再生します。
        """
        wave_data = generate_sine_wave(duration_ms, self.frequency, self.samplerate)
        self.stream.write(wave_data.reshape(-1, 1))

    def play_silence(self, duration_ms):
        """
        指定された期間の無音を再生します。
        """
        silence_data = generate_silence(duration_ms, self.samplerate)
        self.stream.write(silence_data.reshape(-1, 1))

    def close(self):
        """
        オーディオストリームを閉じます。
        stream.stop() は、バッファ内のすべてのデータが再生されるまでブロックします。
        """
        self.stream.stop()
        self.stream.close()

def morse(line):
    """Convert text to the legacy playback sequence using the shared model."""
    return encode_playback_sequence(line)

def play_morse_sequence(morse_line, player):
    """
    モールス符号の文字列を再生します。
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

# --- GUIアプリケーションの定義 ---

class MorseTelegraphApp:
    def __init__(self, master):
        self.master = master
        master.title("電信文作成＆再生")
        master.geometry("1250x900+0+0") # ウィンドウサイズの設定 (横幅x縦幅+左辺の位置+上辺の位置)
        master.resizable(False, False) # ウィンドウサイズ固定

        # 相手方のコールサインStringVariable
        self.their_callsign_variable = tk.StringVar(master)

        # 相手方のロケーションStringVariable
        self.their_state_variable = tk.StringVar(master)
        self.their_state_variable.set(appconfig.STATE_VALUES[0][0])
        self.their_state_values = [item[0] for item in appconfig.STATE_VALUES]
        self.their_city_variable = tk.StringVar(master)
        self.their_city_variable.set(appconfig.CITY_VALUES[0][0])
        self.their_city_values = [item[0] for item in appconfig.CITY_VALUES]

        # トップセクションのメインフレーム (テキストエリアとアクションボタン用)
        self.top_section_frame = tk.LabelFrame(master, text="topsection(master)")
        self.top_section_frame.pack(fill="x", padx=10, pady=(5, 0))
        # テキストエリアのフレーム
        self.text_area_frame = tk.LabelFrame(self.top_section_frame, text="作成中の電信文:")
        self.text_area_frame.grid(row=0, column=0, columnspan=2, sticky="we") # text areaとbuttonsの上部に配置
        # テキストエリア
        self.text_area = scrolledtext.ScrolledText(self.text_area_frame, wrap=tk.WORD, width=70, height=5, font=("Inter", 12))
        self.text_area.pack(fill='x', padx=5, pady=5) # column 0 に配置
        # 縦に並ぶクリアと再生ボタン用のフレーム
        self.action_buttons_vertical_frame = tk.LabelFrame(self.top_section_frame, text="ボタン")
        self.action_buttons_vertical_frame.grid(row=0, column=3, padx=5, pady=3, sticky="e") # column 1 に配置
        # クリアボタン
        self.clear_button = tk.Button(
            self.action_buttons_vertical_frame, text="クリア", command=self.clear_text_area,
            width=15, height=2, font=("Inter", 10), relief=tk.RAISED, bd=3,
            bg="#ffcdd2", fg="#b71c1c", activebackground="#ef9a9a", activeforeground="#880e4f")
        self.clear_button.pack(pady=3) # 縦フレーム内でpack
        # 再生ボタン
        self.play_button = tk.Button(
            self.action_buttons_vertical_frame, text="モールス信号を再生", command=self.play_morse_message,
            width=15, height=2, font=("Inter", 10), relief=tk.RAISED, bd=3,
            bg="#c8e6c9", fg="#1b5e20", activebackground="#a5d6a7", activeforeground="#000000")
        self.play_button.pack(pady=3) # 縦フレーム内でpack
        
        # top_section_frameのグリッドの列の重みを設定し、テキストエリアを伸縮可能にする
        self.top_section_frame.grid_columnconfigure(0, weight=1)
        # top_section_frameのグリッドの行の重みを設定し、テキストエリアの行を縦に伸縮可能にする
        self.top_section_frame.grid_rowconfigure(0, weight=1)

        # コールサインと場所設定の親フレーム
        self.mainentry_frame = tk.LabelFrame(master, text="meinentry(master)")
        self.mainentry_frame.pack(fill='x', padx=10, pady=(5, 0))

        # コールサイン入力と挿入ボタンのフレーム
        self.callsign_frame = tk.LabelFrame(self.mainentry_frame, text="コールサイン", width=100, font=("Inter", 10, "bold"), padx=10, pady=3)
        self.callsign_frame.grid(row=0, column=0, pady=3, sticky="w")
        # ロケーション定型文の入力フレーム
        self.location_frame = tk.LabelFrame(self.mainentry_frame, text="ロケーション", width=100, font=("Inter", 10, "bold"), padx=10, pady=3)
        self.location_frame.grid(row=0, column=1, pady=3, sticky="e")
        # その他のボタンのフレーム
        self.insert_etc_buttons_frame = tk.LabelFrame(self.mainentry_frame, text="その他のボタン", width=100, font=("Inter", 10, "bold"), padx=10, pady=3)
        self.insert_etc_buttons_frame.grid(row=0, column=2, pady=3, sticky='e')

        # 自分のコールサイン
        self.my_callsign_frame = tk.Frame(self.callsign_frame)
        self.my_callsign_frame.pack(fill='x', side='top', pady=3)
        self.my_callsign_label = tk.Label(self.my_callsign_frame, text="自分のコールサイン:")
        self.my_callsign_label.grid(row=0, column=0, padx=5, pady=2, sticky='w')
        self.my_callsign_entry = tk.Entry(self.my_callsign_frame, width=10, font=("Inter", 12))
        self.my_callsign_entry.insert(0, appconfig.MY_CALLSIGN)
        self.my_callsign_entry.grid(row=0, column=1, padx=5, pady=2, sticky='w')
        self.insert_my_callsign_button = tk.Button(
            self.my_callsign_frame, text="挿入 (DE)",
            command=lambda: self.append_text(f"DE {self.my_callsign_entry.get().strip()}"),
            font=("Inter", 10), relief=tk.RAISED, bd=2)
        self.insert_my_callsign_button.grid(row=0, column=2, padx=5, pady=2, sticky='w')
        self.insert_my_callsign_no_DE_button = tk.Button(
            self.my_callsign_frame, text="挿入",
            command=lambda: self.append_text(f"{self.my_callsign_entry.get().strip()}"),
            font=("Inter", 10), relief=tk.RAISED, bd=2)
        self.insert_my_callsign_no_DE_button.grid(row=0, column=3, padx=5, pady=2, sticky='w')

        # 相手方のコールサイン
        self.their_callsign_frame = tk.Frame(self.callsign_frame)
        self.their_callsign_frame.pack(fill='x', side='bottom', pady=3)
        self.their_callsign_label = tk.Label(self.their_callsign_frame, text="相手方のコールサイン:")
        self.their_callsign_label.grid(row=0, column=0, padx=5, pady=2, sticky='w')
        self.their_callsign_entry = tk.Entry(self.their_callsign_frame, width=10, font=("Inter", 12))
        # self.their_callsign_entry.insert(0, "JIJJSNK")
        self.their_callsign_entry.grid(row=0, column=1, padx=5, pady=2, sticky='w')
        self.insert_their_callsign_button = tk.Button(
            self.their_callsign_frame, text="挿入",
            command=lambda: self.append_text(self.their_callsign_entry.get().strip()),
            font=("Inter", 10), relief=tk.RAISED, bd=2)
        self.insert_their_callsign_button.grid(row=0, column=2, padx=5, pady=2, sticky='w')
        self.select_their_callsign_optionmenu = ttk.OptionMenu(
            self.their_callsign_frame, self.their_callsign_variable, 
            *appconfig.THEIR_CALLSIGN, command=self.selected_their_callsign)
        self.select_their_callsign_optionmenu.grid(row=1, column=0, padx=5, pady=2, sticky='w')

        # 自分のロケーション設定
        self.my_location_frame = tk.Frame(self.location_frame)
        self.my_location_frame.pack(fill='x', side='top', pady=3)
        self.my_location_label = tk.Label(self.my_location_frame, text="自分のロケーション")
        self.my_location_label.grid(row=0, column=0, padx=5, pady=2, sticky='w')
        self.my_state_entry = tk.Entry(self.my_location_frame, width=10, font=('Inter', 12))
        self.my_state_entry.insert(0, appconfig.MY_STATE)
        self.my_state_entry.grid(row=0, column=1, padx=5, pady=2, sticky='w')
        self.my_city_entry = tk.Entry(self.my_location_frame, width=10, font=('Inter', 12))
        self.my_city_entry.insert(0, appconfig.MY_CITY)
        self.my_city_entry.grid(row=0, column=2, padx=5, pady=2, sticky='w')
        self.insert_my_location_button = tk.Button(
            self.my_location_frame, text="挿入",
            command=lambda: self.append_text(f"{self.my_state_entry.get().strip()} {self.my_city_entry.get().strip()}"),
            font=("Inter", 10), relief=tk.RAISED, bd=2, height=1)
        self.insert_my_location_button.grid(row=0, column=3, padx=5, pady=2, sticky='w')

        # 相手方のロケーション
        self.their_location_frame = tk.Frame(self.location_frame)
        self.their_location_frame.pack(fill='x', pady=3)
        self.their_location_label = tk.Label(self.their_location_frame, text="相手方のロケーション:")
        self.their_location_label.grid(row=0, column=0, padx=5, pady=2, sticky='w')
        self.their_state_entry = tk.Entry(self.their_location_frame, width=10, font=("Inter", 12))
        self.their_state_entry.grid(row=0, column=1, padx=5, pady=2, sticky='w')
        self.their_city_entry = tk.Entry(self.their_location_frame, width=10, font=("Inter", 12))
        self.their_city_entry.grid(row=0, column=2, padx=5, pady=2, sticky='w')
        self.insert_their_location_button = tk.Button(
            self.their_location_frame, text="挿入",
            command=lambda: self.append_text(f"{self.their_state_entry.get().strip()} {self.their_city_entry.get().strip()}"),
            font=("Inter", 10), relief=tk.RAISED, bd=2, height=1)
        self.insert_their_location_button.grid(row=0, column=3, padx=5, pady=2, sticky='w')
        # ロケーション選択リストメニュー
        self.select_their_location_frame = tk.Frame(self.location_frame)
        self.select_their_location_frame.pack(fill='x', side='bottom', pady=3)
        self.select_their_state_combobox = ttk.Combobox(
            self.select_their_location_frame, values=self.their_state_values, textvariable=self.their_state_variable, 
            width=12, state='readonly')
        self.select_their_state_combobox.grid(row=0, column=0, padx=5, pady=2, sticky='w')
        self.select_their_state_button = tk.Button(
            self.select_their_location_frame, text="選択",command=self.selected_their_state,
            font=("Inter", 10), relief=tk.RAISED, bd=2, height=1)
        self.select_their_state_button.grid(row=0, column=1, padx=5, pady=2, sticky='w')
        self.select_their_city_combobox = ttk.Combobox(
            self.select_their_location_frame, values=self.their_city_values, textvariable=self.their_city_variable, 
            width=12, state='readonly')
        self.select_their_city_combobox.grid(row=0, column=2, padx=5, pady=2, sticky='w')
        self.select_their_city_button = tk.Button(
            self.select_their_location_frame, text="選択",command=self.selected_their_city,
            font=("Inter", 10), relief=tk.RAISED, bd=2, height=1)
        self.select_their_city_button.grid(row=0, column=3, padx=5, pady=2, sticky='w')
        
        # その他のボタン
        # 無音を挿入するボタン 行末にすでに一つ分スペースが存在するのでボタンのコマンド内では8個分＋末尾に入るスペース1個
        self.insert_silense_buttons = tk.Button(
            self.insert_etc_buttons_frame, text="スペース15個分の無音", command=lambda: self.append_text("        "),
            font=("Inter", 10), relief=tk.RAISED, bd=2, height=1)
        self.insert_silense_buttons.grid(row=0, column=0, padx=5, pady=2, sticky='w')
        # 電信文の改行ボタン（次の行へフレーズを挿入させるため）
        self.insert_return_char_buttons = tk.Button(
            self.insert_etc_buttons_frame, text="次の行へ改行する", command=lambda: self.text_area.insert(tk.END, "\n", self.text_area.see(tk.END)),
            relief=tk.RAISED, bd=2, height=1)
        self.insert_return_char_buttons.grid(row=1, column=0, padx=5, pady=2, sticky='w')

        # 電信定型文のフレーム
        self.template_phrase_frame = tk.LabelFrame(master, text="電信定型文", font=("Inter", 10, "bold"), padx=10, pady=3)
        self.template_phrase_frame.pack(pady=3, fill="x", padx=10)

        # 電信定型文の挿入ボタン
        # 全局呼び出し（自局サイン付き）
        self.template_phrase_buttons = tk.Button(
            self.template_phrase_frame, 
            text="全局呼び出し\n（自局サイン付き）", 
            command=lambda: self.append_text(f"CQ CQ CQ DE {self.my_callsign_entry.get().strip()} {self.my_callsign_entry.get().strip()} {self.my_callsign_entry.get().strip()}"), 
            font=("Inter", 10), relief=tk.RAISED, bd=3, bg="#e0e0e0", fg="#333333", activebackground="#c0c0c0", activeforeground="#000000")
        self.template_phrase_buttons.grid(row=0, column=0, padx=5, pady=2)
        # 相手局への呼び出し応答（自局サイン付き）
        self.template_phrase_buttons = tk.Button(
            self.template_phrase_frame, 
            text="相手局への呼び出し応答\n（自局サイン付き）", 
            command=lambda: self.append_text(f"{self.their_callsign_entry.get().strip()} DE {self.my_callsign_entry.get().strip()}"), 
            font=("Inter", 10), relief=tk.RAISED, bd=3, bg="#e0e0e0", fg="#333333", activebackground="#c0c0c0", activeforeground="#000000")
        self.template_phrase_buttons.grid(row=0, column=1, padx=5, pady=2)
        # おはようOMさん、コールありがとう
        self.template_phrase_buttons = tk.Button(
            self.template_phrase_frame, 
            text="おはようございますOMさん\nコールありがとうございます。BT", 
            command=lambda: self.append_text(f"GM DR OM TNK FER UR CALL BT"), 
            font=("Inter", 10), relief=tk.RAISED, bd=3, bg="#e0e0e0", fg="#333333", activebackground="#c0c0c0", activeforeground="#000000")
        self.template_phrase_buttons.grid(row=0, column=2, padx=5, pady=2)
        # RSTは最良、私の発信場所は△△、名前は▽▽です。
        self.template_phrase_buttons = tk.Button(
            self.template_phrase_frame, 
            text="RSTは最良\n私の発信場所△△ 名前は▽▽", 
            command=lambda: self.append_text(f"UR RST 599 ES QTH {self.my_state_entry.get().strip()} {self.my_city_entry.get().strip()}"), 
            font=("Inter", 10), relief=tk.RAISED, bd=3, bg="#e0e0e0", fg="#333333", activebackground="#c0c0c0", activeforeground="#000000")
        self.template_phrase_buttons.grid(row=0, column=3, padx=5, pady=2)



        """
        # ウィジェットテンプレート
        self.template_phrase_buttons = tk.Button(
            self.template_phrase_frame, 
            text="＜定型文表示名＞", 
            command=lambda: self.append_text(f"＜電信符号＞"), 
            font=("Inter", 10), relief=tk.RAISED, bd=3, bg="#e0e0e0", fg="#333333", activebackground="#c0c0c0", activeforeground="#000000")
        self.template_phrase_buttons.grid(row=0, column=1, padx=5, pady=2)
        """
        # 定型句ボタンのフレームを管理するリスト
        self.all_phrase_buttons = []

        # 各カテゴリのボタンフレームを作成
        for category_name, phrases_dict in appconfig.PHRASE_CATEGORIES.items():
            category_frame = tk.LabelFrame(master, text=category_name, font=("Inter", 10, "bold"), padx=10, pady=3)
            category_frame.pack(pady=2, fill="x", padx=10)
            
            row_num = 0
            col_num = 0
            # indexnumの昇順にソートしてボタンを生成 indexnumの代入された変数をコード内で利用しないのでPylanceはnot accessedを知らせるが問題はない
            for indexnum, (text, phrase) in sorted(phrases_dict.items()):
                button = tk.Button(
                    category_frame, text=f"{indexnum}: {text}", command=lambda p=phrase: self.append_text(p), # indexnumの代入変数を試しに利用
                    width=15, height=2, # ボタンの幅を10に削減
                    font=("Inter", 10), relief=tk.RAISED, bd=3,
                    bg="#e0e0e0", fg="#333333", activebackground="#c0c0c0", activeforeground="#000000")
                button.grid(row=row_num, column=col_num, padx=2, pady=2)
                self.all_phrase_buttons.append(button) # ボタンをリストに追加
                
                col_num += 1
                if col_num > 9: # 1行に10のボタンを配置
                    col_num = 0
                    row_num += 1

        self.player_instance = None # MorsePlayerインスタンスを保持
        self._playback_results = queue.Queue()
        self._playback_thread = None
        self._closing = False
        self.master.protocol("WM_DELETE_WINDOW", self._on_close)
        self.master.after(50, self._poll_playback_results)

    def selected_their_callsign(self, selected_callsign):
        """
        相手のコールサイン選択メニューで選んだコールサインを相手方のコールサイン入力ウィジェットに挿入する
        """
        self.their_callsign_entry.delete(0, tk.END)
        self.their_callsign_entry.insert(0, selected_callsign)

    def selected_their_state(self):
        """
        相手のロケーション選択メニューで選んだSTATEをエントリーウィジェットに渡す
        """
        self.their_state_entry.delete(0, tk.END)
        selected_display_value = self.select_their_state_combobox.get()
        for display_name, roman_value in appconfig.STATE_VALUES:
            if display_name == selected_display_value:
                self.their_state_entry.insert(0, roman_value)
                break

    def selected_their_city(self):
        """
        相手のロケーション選択メニューで選んだCITYをエントリーウィジェットに渡す
        """
        self.their_city_entry.delete(0, tk.END)
        selected_display_value = self.select_their_city_combobox.get()
        for display_name, roman_value in appconfig.CITY_VALUES:
            if display_name == selected_display_value:
                self.their_city_entry.insert(0, roman_value)
                break

    def append_text(self, phrase):
        """
        指定されたフレーズをテキストエリアに追加します。
        スペースボタンは半角スペース、それ以外は半角スペースを前後に付けて追加します。
        """
        current_text = self.text_area.get("1.0", tk.END).strip()
        if phrase == " ":
            self.text_area.insert(tk.END, " ")
        else:
            if current_text and not current_text.endswith(" "):
                self.text_area.insert(tk.END, "") # 既存テキストの後にスペースを追加（単語間のスペースが二つになるため消去）
            self.text_area.insert(tk.END, phrase + " ")
        self.text_area.see(tk.END) # カーソルを最後尾に移動

    def clear_text_area(self):
        """
        テキストエリアの内容をクリアします。
        """
        self.text_area.delete("1.0", tk.END)

    def play_morse_message(self):
        """
        テキストエリアのメッセージをモールス信号で再生します。
        GUIがブロックされないように、別スレッドで実行します。
        """
        message = self.text_area.get("1.0", tk.END).strip()
        if not message:
            messagebox.showwarning("警告", "再生する電信文がありません。")
            return

        if self._closing or (self._playback_thread is not None and self._playback_thread.is_alive()):
            return

        # 再生ボタンと他のボタンを無効にする
        self.play_button.config(state=tk.DISABLED, text="再生中...")
        self.text_area.config(state=tk.DISABLED)
        self.clear_button.config(state=tk.DISABLED)
        self.insert_my_callsign_button.config(state=tk.DISABLED)
        self.insert_my_callsign_no_DE_button.config(state=tk.DISABLED) # 追加: DEなし挿入ボタンも無効化
        self.insert_their_callsign_button.config(state=tk.DISABLED)
        self.select_their_callsign_optionmenu.config(state=tk.DISABLED) # 追加: コールサイン選択メニューも無効化
        self.insert_my_location_button.config(state=tk.DISABLED) # 追加: ロケーション挿入ボタンも無効化
        self.insert_their_location_button.config(state=tk.DISABLED) # 追加: ロケーション挿入ボタンも無効化
        self.select_their_state_combobox.config(state=tk.DISABLED) # 追加: 都道府県コンボボックスも無効化
        self.select_their_state_button.config(state=tk.DISABLED) # 追加: 都道府県選択ボタンも無効化
        self.select_their_city_combobox.config(state=tk.DISABLED) # 追加: 市区町村コンボボックスも無効化
        self.select_their_city_button.config(state=tk.DISABLED) # 追加: 市区町村選択ボタンも無効化

        for btn in self.all_phrase_buttons: # すべての定型句ボタンを無効化
            btn.config(state=tk.DISABLED)
        # 定型文ボタンも無効化
        for child in self.template_phrase_frame.winfo_children():
            if isinstance(child, tk.Button):
                child.config(state=tk.DISABLED)


        # 別スレッドは音声処理だけを担当し、結果をQueue経由でGUIスレッドへ返す
        self._playback_thread = threading.Thread(
            target=self._play_morse_in_thread,
            args=(message,),
            name="morse-playback",
        )
        try:
            self._playback_thread.start()
        except Exception as error:
            self._playback_thread = None
            self._enable_buttons()
            self.text_area.config(state=tk.NORMAL)
            messagebox.showerror("再生エラー", "再生スレッドを開始できませんでした: {}".format(error))

    def _play_morse_in_thread(self, message):
        """音声処理だけを行い、結果をスレッドセーフなQueueへ通知する。"""
        player = None
        error_message = None
        try:
            morse_line = morse(message)
            player = MorsePlayer(SAMPLERATE, FREQUENCY)
            play_morse_sequence(morse_line, player)
        except Exception as error:
            error_message = str(error)
        finally:
            try:
                if player is not None:
                    player.close()
            except Exception as error:
                if error_message is None:
                    error_message = str(error)
            self._playback_results.put((error_message is None, error_message))

    def _poll_playback_results(self):
        """QueueをGUIスレッドで処理し、ウィジェットを更新する。"""
        try:
            while True:
                succeeded, error_message = self._playback_results.get_nowait()
                self._playback_thread = None
                if self._closing:
                    self.master.destroy()
                    return
                self._enable_buttons()
                self.text_area.config(state=tk.NORMAL)
                if succeeded:
                    self.text_area.delete("1.0", tk.END)
                else:
                    messagebox.showerror(
                        "再生エラー",
                        "モールス信号の再生中にエラーが発生しました: {}".format(error_message),
                    )
        except queue.Empty:
            pass

        if not self._closing:
            self.master.after(50, self._poll_playback_results)

    def _on_close(self):
        """再生中は音声ストリームの終了通知を受け取るまで破棄を待つ。"""
        self._closing = True
        if self._playback_thread is not None and self._playback_thread.is_alive():
            self.play_button.config(state=tk.DISABLED)
            return
        self.master.destroy()

    def _enable_buttons(self):
        """
        ボタンを再度有効にします。
        """
        self.play_button.config(state=tk.NORMAL, text="モールス信号を再生")
        self.clear_button.config(state=tk.NORMAL)
        self.insert_my_callsign_button.config(state=tk.NORMAL)
        self.insert_my_callsign_no_DE_button.config(state=tk.NORMAL) # 追加: DEなし挿入ボタンも有効化
        self.insert_their_callsign_button.config(state=tk.NORMAL)
        self.select_their_callsign_optionmenu.config(state=tk.NORMAL) # 追加: コールサイン選択メニューも有効化
        self.insert_my_location_button.config(state=tk.NORMAL) # 追加: ロケーション挿入ボタンも有効化
        self.insert_their_location_button.config(state=tk.NORMAL) # 追加: ロケーション挿入ボタンも有効化
        self.select_their_state_combobox.config(state='readonly') # 追加: 都道府県コンボボックスも有効化
        self.select_their_state_button.config(state=tk.NORMAL) # 追加: 都道府県選択ボタンも有効化
        self.select_their_city_combobox.config(state='readonly') # 追加: 市区町村コンボボックスも有効化
        self.select_their_city_button.config(state=tk.NORMAL) # 追加: 市区町村選択ボタンも有効化

        for btn in self.all_phrase_buttons: # すべての定型句ボタンを有効化
            btn.config(state=tk.NORMAL)
        # 定型文ボタンも有効化
        for child in self.template_phrase_frame.winfo_children():
            if isinstance(child, tk.Button):
                child.config(state=tk.NORMAL)

        # self.select_their_state_combobox.bind("<<ComboboxSelected>>", self.selected_their_state)
        # self.select_their_city_combobox.bind("<<ComboboxSelected>>", self.selected_their_city)

if __name__ == "__main__":
    root = tk.Tk()
    app = MorseTelegraphApp(root)
    root.mainloop()
