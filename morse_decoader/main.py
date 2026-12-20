import os
import sys

# Make repository-level modules available when this file is run directly.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import tkinter as tk
import tkinter.scrolledtext as scrolledtext
from tkinter import ttk
import sounddevice as sd
import queue
import threading
import time
from tkinter import messagebox

from morse_decoder_core import MorseDecoderCore
from morse_signal import AdaptiveSignalDetector, DEFAULT_RMS_THRESHOLD, PcmSignalTracker
from morse_audio_devices import format_device_label, query_audio_devices

from morse_decoder_codes import (
    MORSE_CODE_DICT,
    PROSIGN_DECODE_DICT,
    REVERSE_MORSE_CODE_DICT,
)

_STATUS_UPDATE = object()
_AUDIO_THREAD_FINISHED = object()

# --- 定数 ---
# オーディオ設定 (環境に合わせて調整)
SAMPLE_RATE = 44100       # サンプリングレート (Hz)
CHUNK_SIZE = 256         # 解析単位。44.1kHz時約5.8ms
STREAM_BLOCK_SIZE = CHUNK_SIZE * 2  # read回数を減らしつつ解析粒度は維持
RMS_THRESHOLD = DEFAULT_RMS_THRESHOLD  # 起動時校正中の暫定閾値
# RMS_THRESHOLD = 0.02     # 高めの設定例 (ノイズが多い場合)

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

        # ハードウェアに依存しない符号・タイミング解析状態
        self.decoder_core = MorseDecoderCore(
            MORSE_CODE_DICT,
            prosign_code_dict=PROSIGN_DECODE_DICT,
        )
        self._worker_finished = False
        self._closing = False
        self.input_devices = []
        self.input_device_by_label = {"システム既定": None}
        self.input_device_index = None

        # GUIのセットアップ
        self.setup_gui()
        self.refresh_input_devices(show_errors=False)


    def setup_gui(self):
        # 入力デバイス選択行
        device_frame = tk.Frame(self)
        device_frame.pack(pady=(8, 0), padx=10, fill=tk.X)
        self.input_device_variable = tk.StringVar(self)
        self.input_device_combobox = ttk.Combobox(
            device_frame, textvariable=self.input_device_variable,
            state="readonly", width=42
        )
        self.input_device_combobox.pack(side=tk.LEFT, padx=5)
        self.refresh_input_devices_button = tk.Button(
            device_frame, text="入力一覧更新", command=self.refresh_input_devices
        )
        self.refresh_input_devices_button.pack(side=tk.LEFT, padx=5)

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

    def refresh_input_devices(self, show_errors=True):
        """Refresh input devices while preserving the current selection if possible."""
        try:
            devices = query_audio_devices("input")
        except Exception as error:
            self.input_devices = []
            self.input_device_by_label = {"システム既定": None}
            self.input_device_combobox["values"] = ("システム既定",)
            self.input_device_variable.set("システム既定")
            self.input_device_index = None
            if show_errors:
                messagebox.showerror(
                    "デバイス一覧エラー",
                    "入力デバイス一覧を取得できませんでした: {}".format(error),
                )
            return

        current_label = self.input_device_variable.get()
        keep_system_default = current_label == "システム既定"
        previous_index = self.input_device_by_label.get(
            current_label, self.input_device_index
        )
        self.input_devices = devices
        self.input_device_by_label = {"システム既定": None}
        labels = ["システム既定"]
        for device in devices:
            label = format_device_label(device)
            labels.append(label)
            self.input_device_by_label[label] = device["index"]
        self.input_device_combobox["values"] = tuple(labels)

        selected_label = "システム既定"
        if not keep_system_default:
            for label, index in self.input_device_by_label.items():
                if index is not None and index == previous_index:
                    selected_label = label
                    break
            else:
                for device in devices:
                    if device["is_default"]:
                        selected_label = format_device_label(device)
                        break
        self.input_device_variable.set(selected_label)
        self.input_device_index = self.input_device_by_label[selected_label]

    def _select_input_device(self):
        if not "input_device_variable" in self.__dict__:
            self.input_device_index = None
            return None
        label = self.input_device_variable.get()
        if label not in self.input_device_by_label:
            raise ValueError("入力デバイスを一覧から選択してください。")
        self.input_device_index = self.input_device_by_label[label]
        return self.input_device_index

    def update_status_label(self):
        status_text = "状態: デコード中" if self.is_decoding else "状態: 停止中"
        dit_ms = int(self.decoder_core.dit_duration * 1000)
        wpm = int(1200 / dit_ms) if dit_ms > 0 else 0 # WPM = 1200 / Dit(ms) (PARIS基準)
        self.status_label.config(text=f"{status_text} | 短点長: {dit_ms} ms ({wpm} WPM)")


    def start_decoding(self):
        if self.is_decoding or self.audio_thread is not None:
            return

        # 選択された入力デバイスでストリームを開けるか確認
        try:
            selected_device = self._select_input_device()
            with sd.InputStream(
                samplerate=SAMPLE_RATE, channels=1,
                blocksize=STREAM_BLOCK_SIZE, dtype="float32",
                device=selected_device,
            ):
                pass
        except Exception as e:
            # The GUI dialog is the user-facing error path. Avoid a Japanese
            # console print here: CI/redirected consoles may use cp1252 and
            # raise UnicodeEncodeError before the dialog can be shown.
            messagebox.showerror("エラー", f"マイクのオープンに失敗しました。\nマイク設定を確認してください。\n{e}")
            return

        self.is_decoding = True
        self.stop_event.clear()
        self.text_area.config(state=tk.NORMAL) # テキストエリアを有効化
        self.text_area.insert(tk.END, "--- デコード開始 ---\n")
        self.text_area.config(state=tk.DISABLED) # 再度無効化
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        if "input_device_combobox" in self.__dict__:
            self.input_device_combobox.config(state=tk.DISABLED)
            self.refresh_input_devices_button.config(state=tk.DISABLED)

        # 状態リセット
        self.decoder_core.reset()
        self._worker_finished = False

        self.update_status_label()

        # オーディオ処理スレッドを開始
        self.audio_thread = threading.Thread(
            target=self.process_audio, args=(selected_device,), daemon=True
        )
        try:
            self.audio_thread.start()
        except Exception as error:
            self.audio_thread = None
            self.is_decoding = False
            self.text_area.config(state=tk.NORMAL)
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            if "input_device_combobox" in self.__dict__:
                self.input_device_combobox.config(state="readonly")
                self.refresh_input_devices_button.config(state=tk.NORMAL)
            self.update_status_label()
            messagebox.showerror("エラー", "音声処理スレッドを開始できませんでした。\n{}".format(error))
            return

        # キューの監視はGUIスレッドで継続する
        self.check_queue()

    def stop_decoding(self):
        """要求だけを通知し、ワーカー終了後にGUIスレッドで確定処理を行う。"""
        if not self.is_decoding or self.audio_thread is None:
            return

        self.stop_event.set()
        self.stop_button.config(state=tk.DISABLED)
        self.status_label.config(text="状態: 停止処理中...")


    def _flush_idle_character(self):
        """Commit a valid final character after a sufficiently long silence."""
        decoded_character = self.decoder_core.flush()
        if decoded_character:
            self.output_queue.put(decoded_character + "\n")

    def _handle_input_overflow(self):
        """Mark any partial character as uncertain and reset event timing."""
        partial_character = self.decoder_core.flush()
        if partial_character:
            if not partial_character.endswith("?"):
                partial_character += "?"
            self.output_queue.put(partial_character + "\n")
        self.output_queue.put("警告: オーディオ入力がオーバーフローしました\n")

    def process_audio(self, device=None):
        """音声入力ワーカー。PCMサンプル位置で時間を測り、Tkinterには触れない。"""
        signal_detector = AdaptiveSignalDetector(SAMPLE_RATE)
        signal_tracker = PcmSignalTracker(
            SAMPLE_RATE, RMS_THRESHOLD, detector=signal_detector
        )

        try:
            with sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                blocksize=STREAM_BLOCK_SIZE,
                dtype="float32",
                device=device,
            ) as stream:
                print("オーディオストリーム開始")
                stream_info = (
                    "入力ストリーム診断: device={}, blocksize={}, latency={:.1f}ms, "
                    "read={} frames ({:.1f}ms)".format(
                        stream.device,
                        stream.blocksize,
                        stream.latency * 1000.0,
                        STREAM_BLOCK_SIZE,
                        STREAM_BLOCK_SIZE * 1000.0 / SAMPLE_RATE,
                    )
                )
                print(stream_info)
                self.output_queue.put(stream_info + "\n")

                overflow_count = 0
                last_processing_ms = None
                max_processing_ms = 0.0
                processing_budget_ms = STREAM_BLOCK_SIZE * 1000.0 / SAMPLE_RATE

                while not self.stop_event.is_set():
                    audio_buffer, overflowed = stream.read(STREAM_BLOCK_SIZE)
                    if overflowed:
                        overflow_count += 1
                        self._handle_input_overflow()
                        previous_processing = (
                            "未計測" if last_processing_ms is None
                            else "{:.2f}ms".format(last_processing_ms)
                        )
                        diagnostic = (
                            "入力オーバーフロー診断: 累計{}回 / 直前解析処理={} / "
                            "最大解析処理={:.2f}ms / 読み取り周期={:.2f}ms\n"
                        ).format(
                            overflow_count,
                            previous_processing,
                            max_processing_ms,
                            processing_budget_ms,
                        )
                        print(diagnostic.rstrip())
                        self.output_queue.put(diagnostic)
                        signal_tracker.discard_chunk(audio_buffer)
                        continue

                    processing_started = time.perf_counter()
                    # Read in a larger device block, but keep the decoder's
                    # 256-frame analysis resolution for Morse timing.
                    for chunk_start in range(0, len(audio_buffer), CHUNK_SIZE):
                        audio_chunk = audio_buffer[chunk_start:chunk_start + CHUNK_SIZE]
                        transition = signal_tracker.process_chunk(audio_chunk)
                        if transition is not None:
                            previous_state, duration_samples = transition
                            duration = duration_samples / float(SAMPLE_RATE)
                            if previous_state == PcmSignalTracker.SILENCE:
                                self.process_silence_gap(duration)
                            else:
                                self.process_sound_element(duration)

                        if (
                            signal_tracker.state == PcmSignalTracker.SILENCE
                            and signal_tracker.elapsed_samples() >= SAMPLE_RATE * 5
                            and self.decoder_core.current_sequence
                        ):
                            self._flush_idle_character()

                    last_processing_ms = (time.perf_counter() - processing_started) * 1000.0
                    max_processing_ms = max(max_processing_ms, last_processing_ms)

        except sd.PortAudioError as error:
            self.output_queue.put(
                "\nオーディオエラー: {}\nマイクが利用できなくなった可能性があります。\n".format(error)
            )
        except Exception as error:
            import traceback
            traceback.print_exc()
            self.output_queue.put("\n予期せぬエラー: {}\n".format(error))
        finally:
            if signal_tracker.state == PcmSignalTracker.SOUND:
                duration = signal_tracker.elapsed_samples() / float(SAMPLE_RATE)
                self.process_sound_element(duration)
            print("オーディオストリーム終了")
            self.output_queue.put(_AUDIO_THREAD_FINISHED)



    def process_sound_element(self, duration):
        """音の長さをコアへ渡し、適応タイミング変更をGUIへ通知する。"""
        if self.decoder_core.process_sound_element(duration):
            self.output_queue.put(_STATUS_UPDATE)


    def process_silence_gap(self, duration):
        """無音区間をコアへ渡し、復号文字と状態変更をキューへ送る。"""
        decoded, timing_changed = self.decoder_core.process_silence_gap(duration)
        if decoded:
            self.output_queue.put(decoded)
        if timing_changed:
            self.output_queue.put(_STATUS_UPDATE)


    def check_queue(self):
        """QueueをGUIスレッドで処理し、停止完了を確認する。"""
        try:
            while True:
                message = self.output_queue.get_nowait()
                if message is _STATUS_UPDATE:
                    self.update_status_label()
                elif message is _AUDIO_THREAD_FINISHED:
                    self._worker_finished = True
                else:
                    self.text_area.config(state=tk.NORMAL)
                    self.text_area.insert(tk.END, message)
                    self.text_area.see(tk.END)
                    self.text_area.config(state=tk.DISABLED)
        except queue.Empty:
            pass

        if self._worker_finished:
            self._finish_decoding()
        elif self.is_decoding or self.audio_thread is not None:
            self.after(50, self.check_queue)

    def _finish_decoding(self):
        """ワーカー終了後に最終文字を排出し、GUI状態を戻す。"""
        if self.audio_thread is not None and self.audio_thread.is_alive():
            self.after(20, self.check_queue)
            return

        if self.audio_thread is not None:
            self.audio_thread.join()
        self.audio_thread = None
        self._worker_finished = False
        self.is_decoding = False
        self.stop_event.set()

        final_character = self.decoder_core.flush()
        if self._closing:
            self.destroy()
            return

        self.text_area.config(state=tk.NORMAL)
        if final_character:
            self.text_area.insert(tk.END, final_character)
        self.text_area.insert(tk.END, "\n--- デコード停止 ---\n")
        self.text_area.see(tk.END)
        self.text_area.config(state=tk.DISABLED)
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        if "input_device_combobox" in self.__dict__:
            self.input_device_combobox.config(state="readonly")
            self.refresh_input_devices_button.config(state=tk.NORMAL)
        self.update_status_label()


    def on_closing(self):
        """ウィンドウ終了時はワーカーの終了通知を待ってから破棄する。"""
        self._closing = True
        if self.audio_thread is not None:
            self.stop_event.set()
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.DISABLED)
            if "input_device_combobox" in self.__dict__:
                self.input_device_combobox.config(state=tk.DISABLED)
                self.refresh_input_devices_button.config(state=tk.DISABLED)
            return
        self.destroy()

# --- メイン処理 ---
if __name__ == "__main__":
    # 必要なライブラリがインストールされているか確認 (なければpip install ...)
    try:
        import sounddevice
        import numpy
    except ImportError as e:
         print(f"エラー: 必要なライブラリが見つかりません。({e})")
         print("次のコマンドでインストールしてください:")
         print("pip install sounddevice numpy")
         exit()

    app = MorseDecoderApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing) # 閉じるボタンの処理
    app.mainloop()