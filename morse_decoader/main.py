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

from morse_catalog import (
    KIND_NUMBER,
    NAMESPACE_WABUN,
    PROFILE_AMATEUR_JOINED,
    STATUS_AMBIGUOUS,
    STATUS_CONFIRMED,
)
from morse_decoder_catalog import (
    AMATEUR_WABUN_RECEIVE_NAMESPACES,
    AMATEUR_WABUN_ABBREVIATED_NUMERIC_RECEIVE_NAMESPACES,
    INTERNATIONAL_RECEIVE_NAMESPACES,
    build_receiver_catalog,
)
from morse_decoder_core import (
    CandidateFragment,
    MorseDecoderCore,
    CompositeReceiveSessionState,
    RECEIVE_EVENT_PARTIAL_SEQUENCE,
    RECEIVE_EVENT_HORE_AMBIGUOUS,
    RECEIVE_EVENT_HORE_CONFIRMED,
    RECEIVE_EVENT_HORE_UNCERTAIN,
    RECEIVE_EVENT_RATA_OBSERVED,
    RECEIVE_EVENT_RATA_AUTO_RETURN,
    RECEIVE_EVENT_RATA_WITHOUT_CONFIRMED_HORE,
)
from morse_catalog import PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC
from morse_signal import AdaptiveSignalDetector, DEFAULT_RMS_THRESHOLD, PcmSignalTracker
from morse_audio_devices import format_device_label, query_audio_devices
from morse_error_dialog import show_copyable_error

_STATUS_UPDATE = object()
_AUDIO_THREAD_FINISHED = object()
_CANDIDATE_MESSAGE = object()
_RECEIVE_MODE_APPLIED = object()
_ERROR_MESSAGE = object()


def flush_incomplete_receive_fragment(decoder_core, signal_tracker, sample_rate):
    """Preserve a signal interrupted before a character boundary as uncertain."""
    if signal_tracker.state == PcmSignalTracker.SOUND:
        duration = signal_tracker.elapsed_samples() / float(sample_rate)
        decoder_core.process_sound_element(duration)
    return decoder_core.flush_candidates()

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
        self.title("モールス信号デコーダー（欧文・和文複合電信対応）")
        self.geometry("600x400")

        # 状態変数
        self.is_decoding = False
        self.audio_thread = None
        self.stop_event = threading.Event()
        self.output_queue = queue.Queue()
        self.receive_mode_requests = queue.Queue()
        self._pending_receive_mode = None

        # ハードウェアに依存しない符号・タイミング解析状態
        self.decoder_catalog = build_receiver_catalog()
        self.decoder_core = MorseDecoderCore(
            catalog=self.decoder_catalog,
            active_namespaces=INTERNATIONAL_RECEIVE_NAMESPACES,
            mode_transitions={
                "amateur-wabun:control:hore": (
                    AMATEUR_WABUN_RECEIVE_NAMESPACES,
                    PROFILE_AMATEUR_JOINED,
                    "和文（アマチュア連接）",
                ),
                "amateur-wabun:control:rata": (
                    INTERNATIONAL_RECEIVE_NAMESPACES,
                    None,
                    "欧文",
                    (PROFILE_AMATEUR_JOINED, PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC),
                    True,
                ),
            },
        )
        self.candidate_records = {}
        self.receive_session = CompositeReceiveSessionState()
        self._candidate_sequence = 0
        self._worker_finished = False
        self._closing = False
        self.input_devices = []
        self.input_device_by_label = {"システム既定": None}
        self.input_device_index = None

        # GUIのセットアップ
        self.setup_gui()
        self.refresh_input_devices(show_errors=False)


    def setup_gui(self):
        self.geometry("900x680")

        # 入力デバイスと復号モード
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

        mode_frame = tk.Frame(self)
        mode_frame.pack(pady=(5, 0), padx=10, fill=tk.X)
        tk.Label(mode_frame, text="受信符号体系:").pack(side=tk.LEFT, padx=5)
        self.receive_mode_variable = tk.StringVar(self, value="欧文")
        self.receive_mode_combobox = ttk.Combobox(
            mode_frame,
            textvariable=self.receive_mode_variable,
            values=("欧文", "和文（アマチュア連接）", "和文（数字略体）"),
            state="readonly",
            width=20,
        )
        self.receive_mode_combobox.pack(side=tk.LEFT, padx=5)
        self.receive_mode_combobox.bind(
            "<<ComboboxSelected>>", self.on_receive_mode_changed
        )

        tk.Label(
            self,
            text="複合受信: 確定したホレで和文へ切替。ラタ候補を保持したまま欧文へ自動復帰。",
            anchor=tk.W,
        ).pack(anchor=tk.W, padx=16, pady=(0, 2))

        top_frame = tk.Frame(self)
        top_frame.pack(pady=8, fill=tk.X)
        self.start_button = tk.Button(
            top_frame, text="デコード開始", command=self.start_decoding, width=15
        )
        self.start_button.pack(side=tk.LEFT, padx=10)
        self.stop_button = tk.Button(
            top_frame, text="デコード停止", command=self.stop_decoding,
            state=tk.DISABLED, width=15
        )
        self.stop_button.pack(side=tk.LEFT, padx=10)
        self.status_label = tk.Label(
            top_frame, text="状態: 待機中 | 短点長: --- ms", width=30
        )
        self.status_label.pack(side=tk.LEFT, padx=10)

        tk.Label(self, text="受信ログ").pack(anchor=tk.W, padx=12)
        self.text_area = scrolledtext.ScrolledText(
            self, wrap=tk.WORD, height=7, width=90
        )
        self.text_area.pack(pady=(2, 6), padx=10, fill=tk.BOTH)
        self.text_area.insert(tk.END, "受信ログがここに表示されます。\n")
        self.text_area.config(state=tk.DISABLED)

        tk.Label(self, text="受信符号と候補").pack(anchor=tk.W, padx=12)
        candidate_frame = tk.Frame(self)
        candidate_frame.pack(padx=10, fill=tk.BOTH, expand=True)

        # Keep the scrollable candidate list and the selection controls in
        # separate pack containers. Packing a full-height LEFT/RIGHT widget
        # directly into candidate_frame can leave no cavity for the controls.
        candidate_list_frame = tk.Frame(candidate_frame)
        candidate_list_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        columns = ("code", "boundary", "status", "candidates", "selected")
        self.candidate_tree = ttk.Treeview(
            candidate_list_frame, columns=columns, show="headings", height=8
        )
        headings = (
            ("code", "符号列", 90),
            ("boundary", "境界", 85),
            ("status", "判定", 90),
            ("candidates", "候補", 420),
            ("selected", "確定結果", 160),
        )
        for column, heading, width in headings:
            self.candidate_tree.heading(column, text=heading)
            self.candidate_tree.column(column, width=width, stretch=(column == "candidates"))
        self.candidate_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.candidate_scrollbar = ttk.Scrollbar(
            candidate_list_frame, orient=tk.VERTICAL,
            command=self.candidate_tree.yview
        )
        self.candidate_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.candidate_tree.configure(
            yscrollcommand=self.candidate_scrollbar.set
        )
        self.candidate_tree.bind(
            "<<TreeviewSelect>>", self.on_candidate_row_selected
        )

        selection_frame = tk.Frame(candidate_frame)
        selection_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(4, 2))
        self.candidate_listbox = tk.Listbox(
            selection_frame, height=3, selectmode=tk.SINGLE,
            exportselection=False
        )
        self.candidate_listbox.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
        self.candidate_confirm_button = tk.Button(
            selection_frame, text="選択した候補を確定",
            command=self.confirm_candidate_selection, state=tk.DISABLED
        )
        self.candidate_confirm_button.pack(side=tk.LEFT, padx=5)

        result_heading = tk.Frame(self)
        result_heading.pack(fill=tk.X, padx=12)
        tk.Label(
            result_heading, text="解釈結果（未選択候補は明示）"
        ).pack(side=tk.LEFT, anchor=tk.W)
        self.clear_received_data_button = tk.Button(
            result_heading, text="受信データ消去",
            command=self.clear_received_data, state=tk.DISABLED
        )
        self.clear_received_data_button.pack(side=tk.RIGHT, padx=2)
        self.copy_received_data_button = tk.Button(
            result_heading, text="受信データ一括コピー",
            command=self.copy_received_data
        )
        self.copy_received_data_button.pack(side=tk.RIGHT, padx=2)
        self.result_area = scrolledtext.ScrolledText(
            self, wrap=tk.WORD, height=4, width=90
        )
        self.result_area.pack(pady=(2, 8), padx=10, fill=tk.X)
        self.result_area.config(state=tk.DISABLED)

    def _set_decoder_receive_mode(self, selected_mode):
        """Change candidate filtering without clearing timing or receive history."""
        if selected_mode == "和文（アマチュア連接）":
            self.decoder_core.active_namespaces = AMATEUR_WABUN_RECEIVE_NAMESPACES
            self.decoder_core.active_profile = PROFILE_AMATEUR_JOINED
        elif selected_mode == "和文（数字略体）":
            self.decoder_core.active_namespaces = AMATEUR_WABUN_ABBREVIATED_NUMERIC_RECEIVE_NAMESPACES
            self.decoder_core.active_profile = PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC
        else:
            self.decoder_core.active_namespaces = INTERNATIONAL_RECEIVE_NAMESPACES
            self.decoder_core.active_profile = None

    def _apply_pending_receive_mode_if_boundary(self, signal_tracker, boundary_reached=False):
        """Apply a queued profile/filter change only between physical characters."""
        while True:
            try:
                self._pending_receive_mode = self.receive_mode_requests.get_nowait()
            except queue.Empty:
                break
        if self._pending_receive_mode is None:
            return False
        if (
            (not boundary_reached and signal_tracker.state != PcmSignalTracker.SILENCE)
            or self.decoder_core.current_sequence
        ):
            return False
        selected_mode = self._pending_receive_mode
        self._pending_receive_mode = None
        self._set_decoder_receive_mode(selected_mode)
        self.output_queue.put((_RECEIVE_MODE_APPLIED, selected_mode))
        return True

    def _discard_pending_receive_mode_requests(self):
        """Discard manual filter changes superseded by a confirmed control signal."""
        self._pending_receive_mode = None
        while True:
            try:
                self.receive_mode_requests.get_nowait()
            except queue.Empty:
                break

    def _apply_queued_receive_mode_after_worker(self):
        """Apply a deferred profile/filter selection after the worker has stopped."""
        requests = self.__dict__.get("receive_mode_requests")
        if requests is None:
            return
        while True:
            try:
                self._pending_receive_mode = requests.get_nowait()
            except queue.Empty:
                break
        if self._pending_receive_mode is not None:
            selected_mode = self._pending_receive_mode
            self._pending_receive_mode = None
            self._set_decoder_receive_mode(selected_mode)
            self.receive_mode_variable.set(selected_mode)

    def on_receive_mode_changed(self, event=None):
        selected_mode = self.receive_mode_variable.get()
        if self.is_decoding:
            # The selector is disabled during a confirmed Wabun interval.
            # Elsewhere, apply changes at a physical character boundary.
            self.receive_mode_requests.put(selected_mode)
            return
        self._set_decoder_receive_mode(selected_mode)
        self.decoder_core.reset()
        self._clear_candidate_view()
        self.clear_received_data_button.config(
            state=tk.NORMAL if self.text_area.get("1.0", "end-1c") else tk.DISABLED
        )

    def _clear_candidate_view(self):
        self.receive_session.reset()
        self.candidate_records.clear()
        self._candidate_sequence = 0
        self.clear_received_data_button.config(state=tk.DISABLED)
        for item in self.candidate_tree.get_children():
            self.candidate_tree.delete(item)
        self.candidate_listbox.delete(0, tk.END)
        self.candidate_confirm_button.config(state=tk.DISABLED)
        self.result_area.config(state=tk.NORMAL)
        self.result_area.delete("1.0", tk.END)
        self.result_area.config(state=tk.DISABLED)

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
                show_copyable_error(
                    self, "デバイス一覧エラー",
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

    def _entry_display_value(self, entry, resolution=None):
        """Format numeric digits for the text space active at reception time."""
        value = entry.value
        if (
            entry.kind == KIND_NUMBER
            and resolution is not None
            and NAMESPACE_WABUN in (resolution.active_namespaces or ())
        ):
            return value.translate(str.maketrans("0123456789", "０１２３４５６７８９"))
        return value

    def _entry_label(self, entry, resolution=None):
        value = self._entry_display_value(entry, resolution)
        aliases = tuple(alias for alias in entry.aliases if alias != value)
        if aliases:
            value += "（別表記: {}）".format(", ".join(aliases))
        return "{} [{}]".format(value, entry.namespace)

    def _entry_output(self, entry, resolution=None):
        if entry.entry_id == "prosign:AA":
            return "\n"
        return self._entry_display_value(entry, resolution)

    def _render_candidate_fragment(self, fragment, uncertain=False):
        if not isinstance(fragment, CandidateFragment):
            return
        resolution = fragment.resolution
        entries = resolution.filtered_candidates
        session_event = self.receive_session.record(fragment, uncertain=uncertain)
        if fragment.mode_transition and not uncertain:
            self.receive_mode_variable.set(fragment.mode_transition)
            # Keep the profile selector available outside a signal-confirmed
            # Wabun interval, but prevent a manual return from bypassing RATA.
            mode_selector = self.__dict__.get("receive_mode_combobox")
            if mode_selector is not None:
                mode_selector.config(
                    state=(
                        tk.DISABLED
                        if fragment.mode_transition != "欧文"
                        else "readonly"
                    )
                )
        event_labels = {
            RECEIVE_EVENT_HORE_CONFIRMED: "ホレ確定",
            RECEIVE_EVENT_HORE_AMBIGUOUS: "ホレ曖昧",
            RECEIVE_EVENT_HORE_UNCERTAIN: "ホレ不確実",
            RECEIVE_EVENT_RATA_OBSERVED: "ラタ候補観測（復帰条件未成立）",
            RECEIVE_EVENT_RATA_AUTO_RETURN: "ラタ候補保持・欧文自動復帰",
            RECEIVE_EVENT_RATA_WITHOUT_CONFIRMED_HORE: "ラタ候補（ホレ未確認）",
            RECEIVE_EVENT_PARTIAL_SEQUENCE: "部分符号（制御符号prefix候補あり）",
        }
        if session_event.event_type in event_labels:
            status = event_labels[session_event.event_type]
        elif uncertain:
            status = "受信不確実"
        elif resolution.status == STATUS_AMBIGUOUS:
            status = "複数候補"
        elif resolution.status == STATUS_CONFIRMED:
            status = "候補確定"
        else:
            status = "未解読"

        selected = entries[0] if len(entries) == 1 and not uncertain else None
        labels = " / ".join(self._entry_label(entry, resolution) for entry in entries)
        if not labels:
            labels = "候補なし"
        self._candidate_sequence += 1
        iid = "candidate-{}".format(self._candidate_sequence)
        self.candidate_records[iid] = {
            "fragment": fragment,
            "entries": entries,
            "selected": selected,
            "uncertain": uncertain,
            "session_event": session_event,
        }
        self.clear_received_data_button.config(state=tk.NORMAL)
        self.candidate_tree.insert(
            "", tk.END,
            iid=iid,
            values=(
                resolution.raw_code,
                fragment.boundary,
                status,
                labels,
                self._entry_label(selected, resolution) if selected is not None else "",
            ),
        )
        self._refresh_candidate_result()

    def _refresh_candidate_result(self):
        parts = []
        for record in self.candidate_records.values():
            fragment = record["fragment"]
            selected = record["selected"]
            if selected is None:
                parts.append("〔未選択:{}〕".format(fragment.resolution.raw_code))
            elif record["uncertain"]:
                parts.append("〔受信不確実:{}〕".format(self._entry_output(selected, fragment.resolution)))
            else:
                parts.append(self._entry_output(selected, fragment.resolution))
            if fragment.boundary == "WORD":
                if selected is None or self._entry_output(selected, fragment.resolution) != "\n":
                    parts.append(" ")
        self.result_area.config(state=tk.NORMAL)
        self.result_area.delete("1.0", tk.END)
        self.result_area.insert(tk.END, "".join(parts))
        self.result_area.config(state=tk.DISABLED)

    @staticmethod
    def _markdown_cell(value):
        if value is None or value == "":
            return "(なし)"
        return str(value).replace("|", "\\|").replace("\r\n", "<br>").replace("\n", "<br>").replace("\r", "<br>")

    def _format_export_sources(self, entry):
        if not entry.source_refs:
            return "(なし)"
        return "<br>".join(
            "{} / {} / {} / {}".format(
                source.source_id, source.table, source.locator,
                source.verification_status,
            )
            for source in entry.source_refs
        )

    def build_received_data_export(self):
        """Build a compact Markdown report of all receive and interpretation data."""
        lines = [
            "# Morse_denshinKit 受信データ",
            "",
            "| 項目 | 値 |",
            "|---|---|",
            "| 受信モード | {} |".format(self._markdown_cell(self.receive_mode_variable.get())),
            "| 受信レコード数 | {} |".format(len(self.candidate_records)),
            "| 和文区間状態 | {} |".format(
                "継続中（[ホレ]確定後）"
                if self.receive_session.wabun_interval_open
                else "終了（[ラタ]による欧文自動復帰）"
                if self.receive_session.wabun_interval_started
                and self.receive_session.wabun_interval_end_reason == "rata"
                else "終了（[ラタ]による欧文自動復帰）"
                if self.receive_session.wabun_interval_started
                else "未開始／確定なし"
            ),
            "",
            "## 受信符号・境界・判定",
            "",
            "| No. | 受信符号 | 境界 | 判定 | 不確実 | セッション状態 | 制御符号prefix候補 | 有効namespace | profile | state | 確定・選択結果 |",
            "|---:|---|---|---|:---:|---|---|---|---|---|---|",
        ]
        for number, record in enumerate(self.candidate_records.values(), 1):
            fragment = record["fragment"]
            resolution = fragment.resolution
            selected = record["selected"]
            event_labels = {
                RECEIVE_EVENT_HORE_CONFIRMED: "ホレ確定",
                RECEIVE_EVENT_HORE_AMBIGUOUS: "ホレ曖昧",
                RECEIVE_EVENT_HORE_UNCERTAIN: "ホレ不確実",
                RECEIVE_EVENT_RATA_OBSERVED: "ラタ観測（復帰条件未成立）",
                RECEIVE_EVENT_RATA_AUTO_RETURN: "ラタ候補保持・欧文自動復帰",
                RECEIVE_EVENT_RATA_WITHOUT_CONFIRMED_HORE: "ホレ未確認のラタ",
                RECEIVE_EVENT_PARTIAL_SEQUENCE: "部分符号（制御符号prefix候補あり）",
            }
            session_event_type = record["session_event"].event_type
            status = (
                event_labels[session_event_type]
                if session_event_type in event_labels
                else "受信不確実（候補選択）" if record["uncertain"] and selected is not None
                else "受信不確実" if record["uncertain"]
                else "利用者選択" if selected is not None and len(resolution.filtered_candidates) > 1
                else "複数候補" if resolution.status == STATUS_AMBIGUOUS
                else "候補確定" if resolution.status == STATUS_CONFIRMED
                else "未解読"
            )
            lines.append(
                "| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
                    number, self._markdown_cell(resolution.raw_code),
                    self._markdown_cell(fragment.boundary), status,
                    "はい" if record["uncertain"] else "いいえ",
                    self._markdown_cell(record["session_event"].event_type),
                    self._markdown_cell(", ".join(record["session_event"].possible_control_tokens)),
                    self._markdown_cell(", ".join(resolution.active_namespaces or ())),
                    self._markdown_cell(resolution.active_profile),
                    self._markdown_cell(resolution.active_state),
                    self._markdown_cell(self._entry_label(selected, resolution) if selected is not None else "(未選択)"),
                )
            )
        lines.extend(("", "## 候補データ", "",
            "| No. | 候補集合 | 受信符号 | entry_id | code | value | aliases | namespace | kind | transmission_form | standardization_status | profile_ids | state_constraints | source_refs |",
            "|---:|---|---|---|---|---|---|---|---|---|---|---|---|---|"))
        for number, record in enumerate(self.candidate_records.values(), 1):
            resolution = record["fragment"].resolution
            for set_name, entries in (("表示候補", resolution.filtered_candidates), ("全候補", resolution.original_candidates)):
                for entry in entries:
                    values = (number, set_name, resolution.raw_code, entry.entry_id, entry.code, entry.value, ", ".join(entry.aliases), entry.namespace, entry.kind, entry.transmission_form, entry.standardization_status, ", ".join(entry.profile_ids), ", ".join(entry.state_constraints), self._format_export_sources(entry))
                    lines.append("| " + " | ".join(self._markdown_cell(value) for value in values) + " |")
                if not entries:
                    lines.append("| {} | {} | {} | (候補なし) | — | — | — | — | — | — | — | — | — | — |".format(number, set_name, self._markdown_cell(resolution.raw_code)))
        interpreted = self.result_area.get("1.0", "end-1c")
        lines.extend(("", "## 解釈結果", "", "| 結果 |", "|---|", "| {} |".format(self._markdown_cell(interpreted) if interpreted else "(解釈結果なし)"), ""))
        return "\n".join(lines)

    def copy_received_data(self):
        """Copy the complete receive snapshot to the system clipboard."""
        payload = self.build_received_data_export()
        self.clipboard_clear()
        self.clipboard_append(payload)
        self.update()
        messagebox.showinfo("コピー完了", "受信符号・候補データ・確定状態・解釈結果をMarkdown表形式でコピーしました。")

    def clear_received_data(self):
        """Clear the stopped receive session after explicit user confirmation."""
        if self.is_decoding or self.audio_thread is not None:
            return
        if not messagebox.askyesno("受信データ消去の確認", "受信ログ・符号と候補・確定状態・解釈結果を消去します。\nコピー済みのクリップボード内容は消去されません。\n続行しますか？"):
            return
        self._clear_candidate_view()
        self.text_area.config(state=tk.NORMAL)
        self.text_area.delete("1.0", tk.END)
        self.text_area.config(state=tk.DISABLED)
        self.decoder_core.reset()
        self.clear_received_data_button.config(state=tk.DISABLED)
        self.status_label.config(text="受信データを消去しました。")

    def on_candidate_row_selected(self, event=None):
        selection = self.candidate_tree.selection()
        self.candidate_listbox.delete(0, tk.END)
        if not selection:
            self.candidate_confirm_button.config(state=tk.DISABLED)
            return
        record = self.candidate_records.get(selection[0])
        if record is None or not record["entries"]:
            self.candidate_confirm_button.config(state=tk.DISABLED)
            return
        resolution = record["fragment"].resolution
        for entry in record["entries"]:
            self.candidate_listbox.insert(tk.END, self._entry_label(entry, resolution))
        selected = record["selected"]
        if selected is not None:
            for index, entry in enumerate(record["entries"]):
                if entry.entry_id == selected.entry_id:
                    self.candidate_listbox.selection_set(index)
                    break
        self.candidate_confirm_button.config(state=tk.NORMAL)

    def confirm_candidate_selection(self):
        selection = self.candidate_tree.selection()
        candidate_index = self.candidate_listbox.curselection()
        if not selection or not candidate_index:
            return
        iid = selection[0]
        record = self.candidate_records.get(iid)
        if record is None:
            return
        index = candidate_index[0]
        if index < 0 or index >= len(record["entries"]):
            return
        selected = record["entries"][index]
        record["selected"] = selected
        self.candidate_tree.set(iid, "selected", self._entry_label(selected, record["fragment"].resolution))
        status = (
            "受信不確実（候補選択）"
            if record["uncertain"] else "利用者選択"
        )
        self.candidate_tree.set(iid, "status", status)
        self._refresh_candidate_result()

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
            show_copyable_error(self, "エラー", f"マイクのオープンに失敗しました。\nマイク設定を確認してください。\n{e}")
            return

        self.is_decoding = True
        self.stop_event.clear()
        self.text_area.config(state=tk.NORMAL) # テキストエリアを有効化
        self.text_area.insert(tk.END, "--- デコード開始 ---\n")
        self.text_area.config(state=tk.DISABLED) # 再度無効化
        self.clear_received_data_button.config(state=tk.DISABLED)
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        if "input_device_combobox" in self.__dict__:
            self.input_device_combobox.config(state=tk.DISABLED)
            self.refresh_input_devices_button.config(state=tk.DISABLED)
        # Keep profile selection available outside a signal-confirmed Wabun interval.
        self.receive_mode_combobox.config(state="readonly")

        # 状態リセット
        self._pending_receive_mode = None
        while True:
            try:
                self.receive_mode_requests.get_nowait()
            except queue.Empty:
                break
        self.decoder_core.reset()
        self._clear_candidate_view()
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
            self.receive_mode_combobox.config(state="readonly")
            self.clear_received_data_button.config(
                state=tk.NORMAL if self.text_area.get("1.0", "end-1c") else tk.DISABLED
            )
            self.update_status_label()
            show_copyable_error(self, "エラー", "音声処理スレッドを開始できませんでした。\n{}".format(error))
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
        """Resolve a final code after a sufficiently long silence."""
        fragment = self.decoder_core.flush_candidates()
        if fragment is not None:
            self.output_queue.put((_CANDIDATE_MESSAGE, fragment, False))

    def _queue_incomplete_receive_fragment(self, signal_tracker):
        """Queue a final/interrupted physical code without confirming it."""
        fragment = flush_incomplete_receive_fragment(
            self.decoder_core, signal_tracker, signal_tracker.sample_rate
        )
        if fragment is not None:
            self.output_queue.put((_CANDIDATE_MESSAGE, fragment, True))
        return fragment

    def _handle_input_overflow(self, signal_tracker=None):
        """Preserve any interrupted tone and pending code as uncertain."""
        if signal_tracker is None:
            fragment = self.decoder_core.flush_candidates()
            if fragment is not None:
                self.output_queue.put((_CANDIDATE_MESSAGE, fragment, True))
        else:
            self._queue_incomplete_receive_fragment(signal_tracker)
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
                    self._apply_pending_receive_mode_if_boundary(signal_tracker)
                    audio_buffer, overflowed = stream.read(STREAM_BLOCK_SIZE)
                    if overflowed:
                        overflow_count += 1
                        self._handle_input_overflow(signal_tracker)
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
                                fragment = self.process_silence_gap(duration)
                                if fragment is not None and fragment.mode_transition:
                                    # A confirmed control signal takes precedence
                                    # over any profile change queued before its UI
                                    # notification reached the main thread.
                                    self._discard_pending_receive_mode_requests()
                                else:
                                    self._apply_pending_receive_mode_if_boundary(
                                        signal_tracker, boundary_reached=True
                                    )
                            else:
                                self.process_sound_element(duration)

                        if (
                            signal_tracker.state == PcmSignalTracker.SILENCE
                            and signal_tracker.elapsed_samples() >= SAMPLE_RATE * 5
                            and self.decoder_core.current_sequence
                        ):
                            self._flush_idle_character()

                        self._apply_pending_receive_mode_if_boundary(signal_tracker)

                    last_processing_ms = (time.perf_counter() - processing_started) * 1000.0
                    max_processing_ms = max(max_processing_ms, last_processing_ms)

        except sd.PortAudioError as error:
            import traceback
            self.output_queue.put((
                _ERROR_MESSAGE,
                "オーディオエラー",
                "マイクが利用できなくなった可能性があります。\n{}".format(
                    traceback.format_exc()
                ),
            ))
        except Exception as error:
            import traceback
            self.output_queue.put((
                _ERROR_MESSAGE,
                "予期せぬ受信エラー",
                traceback.format_exc(),
            ))
        finally:
            try:
                # Stream stop/error is not a Morse character boundary. Keep the
                # final physical code visible, but never auto-confirm it.
                self._queue_incomplete_receive_fragment(signal_tracker)
            except Exception as error:
                import traceback
                self.output_queue.put((
                    _ERROR_MESSAGE,
                    "受信終了時の部分符号処理エラー",
                    traceback.format_exc(),
                ))
            finally:
                print("オーディオストリーム終了")
                self.output_queue.put(_AUDIO_THREAD_FINISHED)



    def process_sound_element(self, duration):
        """音の長さをコアへ渡し、適応タイミング変更をGUIへ通知する。"""
        if self.decoder_core.process_sound_element(duration):
            self.output_queue.put(_STATUS_UPDATE)


    def process_silence_gap(self, duration):
        """無音区間をコアへ渡し、候補と状態変更をキューへ送る。"""
        fragment, timing_changed = (
            self.decoder_core.process_silence_gap_candidates(duration)
        )
        if fragment is not None:
            self.output_queue.put((_CANDIDATE_MESSAGE, fragment, False))
        if timing_changed:
            self.output_queue.put(_STATUS_UPDATE)
        return fragment


    def check_queue(self):
        """QueueをGUIスレッドで処理し、停止完了を確認する。"""
        try:
            while True:
                message = self.output_queue.get_nowait()
                if (
                    isinstance(message, tuple)
                    and len(message) == 3
                    and message[0] is _ERROR_MESSAGE
                ):
                    show_copyable_error(self, message[1], message[2])
                elif message is _STATUS_UPDATE:
                    self.update_status_label()
                elif message is _AUDIO_THREAD_FINISHED:
                    self._worker_finished = True
                elif (
                    isinstance(message, tuple)
                    and len(message) == 2
                    and message[0] is _RECEIVE_MODE_APPLIED
                ):
                    self.receive_mode_variable.set(message[1])
                elif (
                    isinstance(message, tuple)
                    and len(message) == 3
                    and message[0] is _CANDIDATE_MESSAGE
                ):
                    self._render_candidate_fragment(message[1], message[2])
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
        """ワーカー終了後にGUI状態を戻す。部分符号はワーカー側で不確実記録済み。"""
        if self.audio_thread is not None and self.audio_thread.is_alive():
            self.after(20, self.check_queue)
            return

        if self.audio_thread is not None:
            self.audio_thread.join()
        self.audio_thread = None
        self._worker_finished = False
        self.is_decoding = False
        self.stop_event.set()
        self._apply_queued_receive_mode_after_worker()

        if self._closing:
            self.destroy()
            return

        self.text_area.config(state=tk.NORMAL)
        self.text_area.insert(tk.END, "\n--- デコード停止 ---\n")
        self.text_area.see(tk.END)
        self.text_area.config(state=tk.DISABLED)
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        if "input_device_combobox" in self.__dict__:
            self.input_device_combobox.config(state="readonly")
            self.refresh_input_devices_button.config(state=tk.NORMAL)
        self.receive_mode_combobox.config(state="readonly")
        self.clear_received_data_button.config(
            state=tk.NORMAL if self.candidate_records or self.text_area.get("1.0", "end-1c") else tk.DISABLED
        )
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
            self.receive_mode_combobox.config(state=tk.DISABLED)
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