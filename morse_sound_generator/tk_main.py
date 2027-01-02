# morse_denshin\morse-sound-generator\tk_main.py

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


from morse_sound_generator import appconfig
from morse_error_dialog import show_copyable_error

from morse_encoding import (
    MODE_INTERNATIONAL,
    MODE_WABUN_AMATEUR_JOINED,
    MODE_WABUN_AMATEUR_ABBREVIATED_NUMERIC,
    MODE_COMPOSITE_AMATEUR_JOINED,
    MODE_COMPOSITE_WABUN_ABBREVIATED_NUMERIC,
    encode_playback_sequence,
)
from morse_timing import DEFAULT_DOT_DURATION_MS, play_sequence as play_timing_sequence
from morse_audio import DEFAULT_FREQUENCY, DEFAULT_SAMPLERATE, MorsePlayer
from morse_audio_devices import format_device_label, query_audio_devices

# --- モールス信号生成のための定数とマッピング ---
# DAHは3つのDOTの長さ。
# DOTs間のスペースは1 DOTの長さ。
# 文字間のスペースは1 DAHの長さ。
# 単語間のスペースはDOT DAH DAHの長さ。

# 基本となる単位時間 (ミリ秒)
DOT_DURATION_MS = DEFAULT_DOT_DURATION_MS
DAH_DURATION_MS = 3 * DOT_DURATION_MS

# オーディオ設定
SAMPLERATE = DEFAULT_SAMPLERATE  # サンプルレート (Hz)（デフォルト44100Hz）
FREQUENCY = DEFAULT_FREQUENCY  # トーンの周波数 (Hz)

def morse(line, mode=MODE_INTERNATIONAL):
    """Convert text to the selected Morse playback sequence."""
    return encode_playback_sequence(line, mode)

def play_morse_sequence(morse_line, player):
    """Play a Morse sequence using the shared timing contract."""
    play_timing_sequence(morse_line, player, DOT_DURATION_MS)

# --- GUIアプリケーションの定義 ---

class MorseTelegraphApp:
    def __init__(self, master):
        self.master = master
        master.title("電信文作成＆再生")
        master.geometry("1500x800+0+0") # ウィンドウサイズの設定 (横幅x縦幅+左辺の位置+上辺の位置)
        master.resizable(False, False) # ウィンドウサイズ固定

        # 相手方のコールサインStringVariable
        self.their_callsign_variable = tk.StringVar(master)
        self.their_stations_by_callsign = {item["callsign"]: item for item in appconfig.THEIR_STATIONS}

        # 相手方のロケーションStringVariable
        self.their_state_variable = tk.StringVar(master)
        self.their_state_variable.set(appconfig.STATE_VALUES[0][0])
        self.their_state_values = [item[0] for item in appconfig.STATE_VALUES]
        self.their_city_variable = tk.StringVar(master)
        self.their_city_variable.set(appconfig.CITY_VALUES[0][0])
        self.their_city_values = [item[0] for item in appconfig.CITY_VALUES]

        # 天候・気温の候補選択。置換値は appconfig の対応表から取得する。
        self.weather_variable = tk.StringVar(master, value=appconfig.WEATHER_VALUES[0][0])
        self.temperature_variable = tk.StringVar(master, value=appconfig.TEMPERATURE_VALUES[0][0])
        self.temperature_feel_variable = tk.StringVar(master, value=appconfig.TEMPERATURE_FEEL_VALUES[0][0])
        self.wind_feel_variable = tk.StringVar(master, value=appconfig.WIND_FEEL_VALUES[0][0])

        # トップセクションのメインフレーム (テキストエリアとアクションボタン用)
        self.top_section_frame = tk.LabelFrame(master, text="topsection(master)")
        self.top_section_frame.pack(fill="x", padx=10, pady=(5, 0))
        # テキストエリアのフレーム
        self.text_area_frame = tk.LabelFrame(self.top_section_frame, text="作成中の電信文:")
        self.text_area_frame.grid(row=0, column=0, columnspan=2, sticky="we") # text areaとbuttonsの上部に配置
        # テキストエリア
        self.text_area = scrolledtext.ScrolledText(self.text_area_frame, wrap=tk.WORD, width=70, height=5, font=("Inter", 12))
        self.text_area.pack(fill='x', padx=5, pady=5) # column 0 に配置

        # 送信モード。既存の欧文を既定値として維持する。
        self.morse_mode_variable = tk.StringVar(master, value="欧文")
        self.morse_mode_frame = tk.LabelFrame(
            self.top_section_frame, text="送信方式"
        )
        self.morse_mode_frame.grid(
            row=0, column=2, padx=5, pady=3, sticky="n"
        )
        self.morse_mode_combobox = ttk.Combobox(
            self.morse_mode_frame,
            textvariable=self.morse_mode_variable,
            values=(
                "欧文",
                "和文（アマチュア連接）",
                "和文（数字略体）",
                "欧文・和文複合電信（アマチュア連接）",
                "欧文・和文複合電信（数字略体）",
            ),
            state="readonly",
            width=34,
        )
        self.morse_mode_combobox.pack(padx=5, pady=5)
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

        # 出力デバイス選択
        self.audio_device_frame = tk.LabelFrame(master, text="音声出力デバイス")
        self.audio_device_frame.pack(fill="x", padx=10, pady=(5, 0))
        self.output_device_variable = tk.StringVar(master)
        self.output_device_combobox = ttk.Combobox(
            self.audio_device_frame, textvariable=self.output_device_variable,
            state="readonly", width=70
        )
        self.output_device_combobox.pack(side=tk.LEFT, padx=5, pady=3)
        self.refresh_output_devices_button = tk.Button(
            self.audio_device_frame, text="一覧を更新",
            command=self.refresh_output_devices
        )
        self.refresh_output_devices_button.pack(side=tk.LEFT, padx=5, pady=3)
        self.output_device_status_label = tk.Label(self.audio_device_frame, text="")
        self.output_device_status_label.pack(side=tk.LEFT, padx=5)
        self.output_devices = []
        self.output_device_by_label = {"システム既定": None}
        self.output_device_index = None
        self.refresh_output_devices(show_errors=False)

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
        self.my_name_label = tk.Label(self.my_callsign_frame, text="自局の名前:")
        self.my_name_label.grid(row=1, column=0, padx=5, pady=2, sticky='w')
        self.my_name_entry = tk.Entry(self.my_callsign_frame, width=16, font=("Inter", 12))
        self.my_name_entry.insert(0, appconfig.MY_NAME)
        self.my_name_entry.grid(row=1, column=1, padx=5, pady=2, sticky='w')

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
        self.their_name_label = tk.Label(self.their_callsign_frame, text="相手局の名前:")
        self.their_name_label.grid(row=2, column=0, padx=5, pady=2, sticky='w')
        self.their_name_entry = tk.Entry(self.their_callsign_frame, width=16, font=("Inter", 12))
        self.their_name_entry.grid(row=2, column=1, padx=5, pady=2, sticky='w')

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
            self.insert_etc_buttons_frame, text="次の行へ改行する", command=self.insert_newline,
            relief=tk.RAISED, bd=2, height=1)
        self.insert_return_char_buttons.grid(row=1, column=0, padx=5, pady=2, sticky='w')

        # 天候・気温の候補選択（都道府県と同様に候補を事前定義）。
        self.weather_frame = tk.LabelFrame(self.mainentry_frame, text="天候・気温", font=("Inter", 10, "bold"), padx=8, pady=3)
        self.weather_frame.grid(row=0, column=3, pady=3, sticky="w")
        weather_controls = [
            ("天候:", "weather_variable", appconfig.WEATHER_VALUES, 10),
            ("気温:", "temperature_variable", appconfig.TEMPERATURE_VALUES, 10),
            ("気温の体感:", "temperature_feel_variable", appconfig.TEMPERATURE_FEEL_VALUES, 12),
            ("風の体感:", "wind_feel_variable", appconfig.WIND_FEEL_VALUES, 12),
        ]
        self.weather_comboboxes = []
        for row, (label, variable_name, choices, width) in enumerate(weather_controls):
            tk.Label(self.weather_frame, text=label).grid(row=row, column=0, padx=3, pady=1, sticky="w")
            combobox = ttk.Combobox(
                self.weather_frame,
                textvariable=getattr(self, variable_name),
                values=[item[0] for item in choices],
                width=width,
                state="readonly",
            )
            combobox.grid(row=row, column=1, padx=3, pady=1, sticky="w")
            self.weather_comboboxes.append(combobox)

        # 電信定型文・定型句ボタンをひとつのスクロール領域にまとめる。
        self.phrase_scroll_frame = tk.LabelFrame(
            master, text="電信定型文・略語符号", font=("Inter", 10, "bold"),
            padx=5, pady=3
        )
        self.phrase_scroll_frame.pack(pady=3, fill="x", padx=10)

        self.template_phrase_controls_frame = tk.Frame(self.phrase_scroll_frame)
        self.template_phrase_controls_frame.pack(fill="x", padx=5, pady=(0, 3))
        self.template_phrase_toggle_button = tk.Button(
            self.template_phrase_controls_frame,
            text="電信定型文を非表示",
            command=self.toggle_template_phrase_visibility,
            font=("Inter", 9), relief=tk.RAISED, bd=2,
        )
        self.template_phrase_toggle_button.pack(side=tk.LEFT)

        self.phrase_scroll_canvas = tk.Canvas(
            self.phrase_scroll_frame, height=330, highlightthickness=0
        )
        self.phrase_scrollbar = ttk.Scrollbar(
            self.phrase_scroll_frame, orient="vertical",
            command=self.phrase_scroll_canvas.yview
        )
        self.phrase_scroll_canvas.configure(
            yscrollcommand=self.phrase_scrollbar.set
        )
        self.phrase_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.phrase_scroll_canvas.pack(side=tk.LEFT, fill="both", expand=True)

        self.phrase_scroll_content = tk.Frame(self.phrase_scroll_canvas)
        self.phrase_scroll_window = self.phrase_scroll_canvas.create_window(
            (0, 0), window=self.phrase_scroll_content, anchor="nw"
        )
        self.phrase_scroll_content.bind(
            "<Configure>", self._update_phrase_scroll_region
        )
        self.phrase_scroll_canvas.bind(
            "<Configure>", self._resize_phrase_scroll_content
        )
        # Windows のホイール操作に加え、Linux の Button-4/5 も受け付ける。
        self.master.bind_all("<MouseWheel>", self._on_phrase_mousewheel, add="+")
        self.master.bind_all("<Button-4>", self._on_phrase_mousewheel, add="+")
        self.master.bind_all("<Button-5>", self._on_phrase_mousewheel, add="+")

        # 電信定型文のフレーム
        self.template_phrase_frame = tk.LabelFrame(
            self.phrase_scroll_content, text="電信定型文",
            font=("Inter", 10, "bold"), padx=10, pady=3
        )
        self.template_phrase_frame.pack(pady=3, fill="x", padx=5)

        # 電信定型文の挿入ボタンは appconfig の定義から生成する。
        for button_config in appconfig.TEMPLATE_PHRASE_BUTTONS:
            # Composite-telegraphy templates use the explicit inline-switching encoder.
            if not button_config.get("sendable", True):
                continue
            button = tk.Button(
                self.template_phrase_frame,
                text=button_config["label"],
                command=lambda template=button_config["template"]: self.append_text(
                    self._resolve_template_phrase(template)
                ),
                font=("Inter", 10), relief=tk.RAISED, bd=3,
                bg="#e0e0e0", fg="#333333",
                activebackground="#c0c0c0", activeforeground="#000000")
            button.grid(
                row=button_config["row"],
                column=button_config["column"],
                padx=5, pady=2)

        # 定型句ボタンのフレームを管理するリスト
        self.all_phrase_buttons = []

        # 各カテゴリのボタンフレームを作成
        for category_name, phrases_dict in appconfig.PHRASE_CATEGORIES.items():
            category_frame = tk.LabelFrame(
                self.phrase_scroll_content, text=category_name,
                font=("Inter", 10, "bold"), padx=10, pady=3
            )
            category_frame.pack(pady=2, fill="x", padx=5)
            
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

    def toggle_template_phrase_visibility(self):
        """Show or hide only the 電信定型文 buttons in the shared phrase panel."""
        if self.template_phrase_frame.winfo_manager():
            self.template_phrase_frame.pack_forget()
            self.template_phrase_toggle_button.config(text="電信定型文を表示")
        else:
            category_frames = [
                child for child in self.phrase_scroll_content.winfo_children()
                if child is not self.template_phrase_frame
            ]
            pack_options = {"pady": 3, "fill": "x", "padx": 5}
            if category_frames:
                self.template_phrase_frame.pack(
                    before=category_frames[0], **pack_options
                )
            else:
                self.template_phrase_frame.pack(**pack_options)
            self.template_phrase_toggle_button.config(text="電信定型文を非表示")

        self._update_phrase_scroll_region()

    def _update_phrase_scroll_region(self, event=None):
        """Update the scrollable bounds after phrase widgets are laid out."""
        self.phrase_scroll_canvas.configure(
            scrollregion=self.phrase_scroll_canvas.bbox("all")
        )

    def _resize_phrase_scroll_content(self, event):
        """Keep the embedded phrase frame as wide as the visible canvas."""
        self.phrase_scroll_canvas.itemconfigure(
            self.phrase_scroll_window, width=event.width
        )

    def _on_phrase_mousewheel(self, event):
        """Scroll phrase controls only while the pointer is over that panel."""
        pointer_x = self.master.winfo_pointerx()
        pointer_y = self.master.winfo_pointery()
        hovered_widget = self.master.winfo_containing(pointer_x, pointer_y)
        content_path = str(self.phrase_scroll_content)
        if hovered_widget is None:
            return

        hovered_path = str(hovered_widget)
        if hovered_path != content_path and not hovered_path.startswith(content_path + "."):
            return

        if getattr(event, "num", None) == 4:
            direction = -1
        elif getattr(event, "num", None) == 5:
            direction = 1
        else:
            delta = getattr(event, "delta", 0)
            if not delta:
                return
            # Windows reports multiples of 120; other Tk platforms may not.
            direction = -1 if delta > 0 else 1

        self.phrase_scroll_canvas.yview_scroll(direction * 3, "units")

    def refresh_output_devices(self, show_errors=True):
        """Refresh the selectable output devices without changing playback state."""
        try:
            devices = query_audio_devices("output")
        except Exception as error:
            self.output_devices = []
            self.output_device_by_label = {"システム既定": None}
            self.output_device_combobox["values"] = ("システム既定",)
            self.output_device_variable.set("システム既定")
            self.output_device_index = None
            self.output_device_status_label.config(text="一覧取得失敗")
            if show_errors:
                show_copyable_error(
                    self, "デバイス一覧エラー",
                    "出力デバイス一覧を取得できませんでした: {}".format(error),
                )
            return

        current_label = self.output_device_variable.get()
        keep_system_default = current_label == "システム既定"
        previous_index = self.output_device_by_label.get(
            current_label, self.output_device_index
        )
        self.output_devices = devices
        self.output_device_by_label = {"システム既定": None}
        labels = ["システム既定"]
        for device in devices:
            label = format_device_label(device)
            labels.append(label)
            self.output_device_by_label[label] = device["index"]
        self.output_device_combobox["values"] = tuple(labels)

        selected_label = "システム既定"
        if not keep_system_default:
            for label, index in self.output_device_by_label.items():
                if index == previous_index and index is not None:
                    selected_label = label
                    break
            else:
                for device in devices:
                    if device["is_default"]:
                        selected_label = format_device_label(device)
                        break
        self.output_device_variable.set(selected_label)
        self.output_device_index = self.output_device_by_label[selected_label]
        self.output_device_status_label.config(
            text="{}台".format(len(devices)) if devices else "出力デバイスなし"
        )

    def _select_output_device(self):
        label = self.output_device_variable.get()
        if label not in self.output_device_by_label:
            raise ValueError("出力デバイスを一覧から選択してください。")
        self.output_device_index = self.output_device_by_label[label]
        return self.output_device_index

    def selected_their_callsign(self, selected_callsign):
        """
        相手のコールサイン選択メニューで選んだコールサインを相手方のコールサイン入力ウィジェットに挿入する
        """
        self.their_callsign_entry.delete(0, tk.END)
        self.their_callsign_entry.insert(0, selected_callsign)
        station = self.their_stations_by_callsign.get(selected_callsign)
        for entry, field in (
            (self.their_name_entry, "name"),
            (self.their_state_entry, "state"),
            (self.their_city_entry, "city"),
        ):
            value = station.get(field, "") if station else ""
            entry.delete(0, tk.END)
            entry.insert(0, value)

        # Keep the read-only selectors consistent with the auto-filled entries.
        # Values absent from the predefined lists remain in the entry fields,
        # while the selectors return to their neutral prompt.
        state_display = {
            roman_value: display_name
            for display_name, roman_value in appconfig.STATE_VALUES
        }
        city_display = {
            roman_value: display_name
            for display_name, roman_value in appconfig.CITY_VALUES
        }
        self.their_state_variable.set(
            state_display.get(station.get("state", ""), appconfig.STATE_VALUES[0][0])
            if station else appconfig.STATE_VALUES[0][0]
        )
        self.their_city_variable.set(
            city_display.get(station.get("city", ""), appconfig.CITY_VALUES[0][0])
            if station else appconfig.CITY_VALUES[0][0]
        )

    def selected_their_state(self):
        """
        相手のロケーション選択メニューで選んだSTATEをエントリーウィジェットに渡す
        """
        selected_display_value = self.select_their_state_combobox.get()
        for display_name, roman_value in appconfig.STATE_VALUES:
            if display_name == selected_display_value and roman_value != "None":
                self.their_state_entry.delete(0, tk.END)
                self.their_state_entry.insert(0, roman_value)
                break

    def selected_their_city(self):
        """
        相手のロケーション選択メニューで選んだCITYをエントリーウィジェットに渡す
        """
        selected_display_value = self.select_their_city_combobox.get()
        for display_name, roman_value in appconfig.CITY_VALUES:
            if display_name == selected_display_value and roman_value != "None":
                self.their_city_entry.delete(0, tk.END)
                self.their_city_entry.insert(0, roman_value)
                break

    def insert_newline(self):
        """Insert a source line ending, then scroll as a separate GUI operation."""
        self.text_area.insert(tk.END, "\n")
        self.text_area.mark_set(tk.INSERT, tk.END)
        self.text_area.see(tk.INSERT)

    def _get_message_text(self):
        """Remove only Tk Text's mandatory final newline, preserving user lines."""
        return self.text_area.get("1.0", tk.END)[:-1]

    def _resolve_template_phrase(self, template):
        """設定された定型文のプレースホルダーを現在の入力値で置換する。"""
        def entry_value(attribute):
            widget = getattr(self, attribute, None)
            return widget.get().strip() if widget is not None else ""

        def selected_value(attribute, choices):
            variable = getattr(self, attribute, None)
            if variable is None:
                return ""
            return dict(choices).get(variable.get(), "")

        values = {
            "my_callsign": entry_value("my_callsign_entry"),
            "their_callsign": entry_value("their_callsign_entry"),
            "my_state": entry_value("my_state_entry"),
            "my_city": entry_value("my_city_entry"),
            "my_1stname": entry_value("my_name_entry"),
            "their_1stname": entry_value("their_name_entry"),
            "their_city": entry_value("their_city_entry"),
            "my_weather": selected_value("weather_variable", appconfig.WEATHER_VALUES),
            "my_temperature": selected_value("temperature_variable", appconfig.TEMPERATURE_VALUES),
            "my_temperaturefeel": selected_value("temperature_feel_variable", appconfig.TEMPERATURE_FEEL_VALUES),
            "my_windfeel": selected_value("wind_feel_variable", appconfig.WIND_FEEL_VALUES),
        }
        return template.format_map(values)

    def append_text(self, phrase):
        """
        指定されたフレーズをテキストエリアに追加します。
        スペースボタンは半角スペース、それ以外は必要な単語区切りを補って追加します。
        """
        current_text = self._get_message_text()
        if phrase == " ":
            self.text_area.insert(tk.END, " ")
        else:
            if current_text and not current_text[-1].isspace():
                self.text_area.insert(tk.END, " ")
            self.text_area.insert(tk.END, phrase + " ")
        self.text_area.see(tk.END) # カーソルを最後尾に移動

    def clear_text_area(self):
        """
        テキストエリアの内容をクリアします。
        """
        self.text_area.delete("1.0", tk.END)

    def _set_entry_widgets_state(self, state):
        """Set all message-composition Entry widgets to the requested state."""
        for widget_name in (
            "my_callsign_entry",
            "their_callsign_entry",
            "my_state_entry",
            "my_city_entry",
            "their_state_entry",
            "their_city_entry",
            "my_name_entry",
            "their_name_entry",
        ):
            widget = getattr(self, widget_name, None)
            if widget is not None:
                widget.config(state=state)

    def _get_selected_mode(self):
        """Return the stable encoder mode selected by the GUI."""
        if not hasattr(self, "morse_mode_variable"):
            return MODE_INTERNATIONAL
        selected = self.morse_mode_variable.get()
        modes = {
            "欧文": MODE_INTERNATIONAL,
            "和文（アマチュア連接）": MODE_WABUN_AMATEUR_JOINED,
            "和文（数字略体）": MODE_WABUN_AMATEUR_ABBREVIATED_NUMERIC,
            "欧文・和文複合電信（アマチュア連接）": MODE_COMPOSITE_AMATEUR_JOINED,
            "欧文・和文複合電信（数字略体）": MODE_COMPOSITE_WABUN_ABBREVIATED_NUMERIC,
        }
        if selected not in modes:
            raise ValueError("送信モードの選択値が不正です: {}".format(selected))
        return modes[selected]

    def play_morse_message(self):
        """
        テキストエリアのメッセージをモールス信号で再生します。
        GUIがブロックされないように、別スレッドで実行します。
        """
        message = self._get_message_text()
        if not message.strip(" \t"):
            messagebox.showwarning("警告", "再生する電信文がありません。")
            return

        if self._closing or (self._playback_thread is not None and self._playback_thread.is_alive()):
            return

        try:
            self._playback_mode = self._get_selected_mode()
        except ValueError as error:
            show_copyable_error(self, "モード選択エラー", str(error))
            return

        # Validate and encode on the GUI thread before changing any widget state
        # or starting the playback worker. The worker receives only a ready
        # sequence and is responsible solely for audio playback.
        try:
            morse_line = morse(message, self._playback_mode)
        except ValueError as error:
            show_copyable_error(
                self, "入力検証エラー",
                "送信できない入力があります: {}".format(error),
            )
            return

        # 選択デバイスを再生開始時に固定し、再生中の変更を防ぐ
        if hasattr(self, "output_device_variable"):
            try:
                self._select_output_device()
            except ValueError as error:
                show_copyable_error(self, "デバイス選択エラー", str(error))
                return
        else:
            # Keep the worker callable in non-GUI integrations and lifecycle tests.
            self.output_device_index = None

        # 再生ボタンと他のボタンを無効にする
        self.play_button.config(state=tk.DISABLED, text="再生中...")
        if hasattr(self, "output_device_combobox"):
            self.output_device_combobox.config(state=tk.DISABLED)
            self.refresh_output_devices_button.config(state=tk.DISABLED)
        self.text_area.config(state=tk.DISABLED)
        if hasattr(self, "morse_mode_combobox"):
            self.morse_mode_combobox.config(state=tk.DISABLED)
        self._set_entry_widgets_state(tk.DISABLED)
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
        for combobox in getattr(self, "weather_comboboxes", []):
            combobox.config(state=tk.DISABLED)
        for btn in self.all_phrase_buttons: # すべての定型句ボタンを無効化
            btn.config(state=tk.DISABLED)
        # 定型文ボタンも無効化
        for child in self.template_phrase_frame.winfo_children():
            if isinstance(child, tk.Button):
                child.config(state=tk.DISABLED)


        # 別スレッドは音声処理だけを担当し、結果をQueue経由でGUIスレッドへ返す
        self._playback_thread = threading.Thread(
            target=self._play_morse_in_thread,
            args=(morse_line,),
            name="morse-playback",
        )
        try:
            self._playback_thread.start()
        except Exception as error:
            self._playback_thread = None
            self._enable_buttons()
            self.text_area.config(state=tk.NORMAL)
            show_copyable_error(self, "再生エラー", "再生スレッドを開始できませんでした: {}".format(error))

    def _play_morse_in_thread(self, morse_line):
        """Play a prevalidated sequence and report its result through the Queue."""
        player = None
        error_message = None
        try:
            selected_device = getattr(self, "output_device_index", None)
            if selected_device is None:
                player = MorsePlayer(SAMPLERATE, FREQUENCY)
            else:
                player = MorsePlayer(
                    SAMPLERATE, FREQUENCY, device=selected_device
                )
            play_morse_sequence(morse_line, player)
        except Exception:
            import traceback
            error_message = traceback.format_exc()
        finally:
            try:
                if player is not None:
                    player.close()
            except Exception:
                import traceback
                if error_message is None:
                    error_message = traceback.format_exc()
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
                    show_copyable_error(
                        self, "再生エラー",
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
        self._set_entry_widgets_state(tk.NORMAL)
        self.play_button.config(state=tk.NORMAL, text="モールス信号を再生")
        if hasattr(self, "morse_mode_combobox"):
            self.morse_mode_combobox.config(state="readonly")
        if hasattr(self, "output_device_combobox"):
            self.output_device_combobox.config(state="readonly")
            self.refresh_output_devices_button.config(state=tk.NORMAL)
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
        for combobox in getattr(self, "weather_comboboxes", []):
            combobox.config(state="readonly")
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
