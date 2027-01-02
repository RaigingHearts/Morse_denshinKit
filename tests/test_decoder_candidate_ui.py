import ast
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

from morse_catalog import (
    CandidateResolution,
    KIND_CHARACTER,
    NAMESPACE_RECEIVER_ONLY,
    NAMESPACE_WABUN,
    PROFILE_AMATEUR_JOINED,
    STATUS_AMBIGUOUS,
    MorseEntry,
)
from morse_decoder_core import CandidateFragment, ReceiveSessionState, RECEIVE_EVENT_PARTIAL_SEQUENCE


ROOT = Path(__file__).resolve().parents[1]
DECODER_PATH = ROOT / "morse_decoader" / "main.py"


def load_decoder_module():
    numpy_stub = types.ModuleType("numpy")
    sounddevice_stub = types.ModuleType("sounddevice")
    sounddevice_stub.PortAudioError = type("PortAudioError", (Exception,), {})
    sounddevice_stub.InputStream = mock.Mock()
    with mock.patch.object(sys, "path", [str(ROOT)] + sys.path):
        with mock.patch.dict(
            sys.modules,
            {"numpy": numpy_stub, "sounddevice": sounddevice_stub},
        ):
            spec = importlib.util.spec_from_file_location(
                "morse_decoder_candidate_ui_under_test", DECODER_PATH
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    return module


class FakeTree:
    def __init__(self):
        self.rows = {}
        self.selected = ()

    def insert(self, parent, index, iid, values):
        self.rows[iid] = dict(zip(
            ("code", "boundary", "status", "candidates", "selected"), values
        ))
        return iid

    def selection(self):
        return self.selected

    def get_children(self):
        return tuple(self.rows)

    def delete(self, iid):
        self.rows.pop(iid, None)

    def set(self, iid, column, value):
        self.rows[iid][column] = value


class FakeListbox:
    def __init__(self):
        self.items = []
        self.selected = ()

    def delete(self, start, end):
        self.items = []
        self.selected = ()

    def insert(self, index, value):
        self.items.append(value)

    def selection_set(self, index):
        self.selected = (index,)

    def curselection(self):
        return self.selected


class FakeText:
    def __init__(self):
        self.value = ""

    def config(self, **kwargs):
        pass

    def delete(self, start, end):
        self.value = ""

    def insert(self, index, value):
        self.value += value

    def get(self, start, end):
        return self.value


class FakeVariable:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class FakeButton:
    def config(self, **kwargs):
        self.state = kwargs.get("state")


class CandidateSelectionUiTests(unittest.TestCase):
    def test_candidate_selection_controls_have_a_reserved_layout_area(self):
        tree = ast.parse(DECODER_PATH.read_text(encoding="utf-8"))
        setup_gui = next(
            node for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == "MorseDecoderApp"
        )
        setup_gui = next(
            node for node in setup_gui.body
            if isinstance(node, ast.FunctionDef) and node.name == "setup_gui"
        )

        assignments = {}
        pack_sides = {}
        for node in ast.walk(setup_gui):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        assignments[target.id] = node.value
                    elif isinstance(target, ast.Attribute):
                        assignments[target.attr] = node.value
            if (
                isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Attribute)
                and node.value.func.attr == "pack"
                and isinstance(node.value.func.value, ast.Name)
            ):
                side = next(
                    (kw.value.attr for kw in node.value.keywords
                     if kw.arg == "side"
                     and isinstance(kw.value, ast.Attribute)),
                    None,
                )
                pack_sides[node.value.func.value.id] = side

        def constructor_parent(name):
            call = assignments[name]
            self.assertIsInstance(call, ast.Call)
            self.assertTrue(call.args)
            self.assertIsInstance(call.args[0], ast.Name)
            return call.args[0].id

        self.assertEqual(constructor_parent("candidate_list_frame"), "candidate_frame")
        self.assertEqual(constructor_parent("candidate_tree"), "candidate_list_frame")
        self.assertEqual(constructor_parent("selection_frame"), "candidate_frame")
        self.assertEqual(pack_sides.get("candidate_list_frame"), "TOP")
        self.assertEqual(pack_sides.get("selection_frame"), "BOTTOM")

    @classmethod
    def setUpClass(cls):
        cls.module = load_decoder_module()

    def make_app(self):
        app = self.module.MorseDecoderApp.__new__(
            self.module.MorseDecoderApp
        )
        app.candidate_records = {}
        app.receive_session = ReceiveSessionState()
        app._candidate_sequence = 0
        app.candidate_tree = FakeTree()
        app.candidate_listbox = FakeListbox()
        app.candidate_confirm_button = FakeButton()
        app.result_area = FakeText()
        app.text_area = FakeText()
        app.clear_received_data_button = FakeButton()
        app.status_label = FakeButton()
        app.receive_mode_combobox = FakeButton()
        app.is_decoding = False
        app.audio_thread = None
        app.decoder_core = mock.Mock()
        app.receive_mode_variable = FakeVariable("和文（アマチュア連接）")
        app.clipboard_clear = mock.Mock()
        app.clipboard_append = mock.Mock()
        app.update = mock.Mock()
        return app

    def make_fragment(self):
        latin = MorseEntry(
            "receiver-only:left-parenthesis", "-.--.", "(",
            NAMESPACE_RECEIVER_ONLY, KIND_CHARACTER,
        )
        wabun = MorseEntry(
            "wabun:ru", "-.--.", "ル",
            NAMESPACE_WABUN, KIND_CHARACTER,
        )
        resolution = CandidateResolution(
            raw_code="-.--.",
            original_candidates=(latin, wabun),
            filtered_candidates=(latin, wabun),
            active_namespaces=(NAMESPACE_RECEIVER_ONLY, NAMESPACE_WABUN),
            active_profile=None,
            active_state=None,
            status=STATUS_AMBIGUOUS,
        )
        return CandidateFragment(resolution, "CHARACTER"), latin, wabun

    def test_ambiguous_candidate_is_not_selected_automatically(self):
        app = self.make_app()
        fragment, latin, wabun = self.make_fragment()

        app._render_candidate_fragment(fragment)

        record = app.candidate_records["candidate-1"]
        self.assertIsNone(record["selected"])
        self.assertEqual(
            app.candidate_tree.rows["candidate-1"]["status"],
            "複数候補",
        )
        self.assertIn("未選択", app.result_area.value)

    def test_uncertain_partial_control_prefix_is_labeled_and_exported(self):
        app = self.make_app()
        resolution = CandidateResolution(
            raw_code="-..--",
            original_candidates=(),
            filtered_candidates=(),
            active_namespaces=None,
            active_profile=None,
            active_state=None,
            status="UNKNOWN",
        )
        fragment = CandidateFragment(resolution, "FINAL")

        app._render_candidate_fragment(fragment, uncertain=True)

        self.assertEqual(
            app.candidate_tree.rows["candidate-1"]["status"],
            "部分符号（制御符号prefix候補あり）",
        )
        exported = app.build_received_data_export()
        self.assertIn(RECEIVE_EVENT_PARTIAL_SEQUENCE, exported)
        self.assertIn("[ホレ]", exported)

    def test_confirmed_hore_interval_is_summarized_in_export(self):
        app = self.make_app()
        hore = MorseEntry(
            "amateur-wabun:control:hore", "-..---", "[ホレ]",
            "APPLICATION_CONTROL", "CONTROL",
        )
        resolution = CandidateResolution(
            raw_code="-..---",
            original_candidates=(hore,),
            filtered_candidates=(hore,),
            active_namespaces=("APPLICATION_CONTROL",),
            active_profile=None,
            active_state=None,
            status="CONFIRMED",
        )
        app._render_candidate_fragment(CandidateFragment(resolution, "CHARACTER"))

        exported = app.build_received_data_export()

        self.assertIn("継続中（[ホレ]確定後）", exported)
        self.assertIn("HORE_CONFIRMED", exported)

    def test_ar_alias_is_shown_with_one_candidate_and_exported_as_alias(self):
        app = self.make_app()
        ar = MorseEntry(
            "prosign:AR", ".-.-.", "[AR]（メッセージ終了）",
            "PROSIGN", "CONTROL", aliases=("+",),
        )
        resolution = CandidateResolution(
            raw_code=".-.-.",
            original_candidates=(ar,),
            filtered_candidates=(ar,),
            active_namespaces=("PROSIGN", "RECEIVER_ONLY"),
            active_profile=None,
            active_state=None,
            status="CONFIRMED",
        )
        app._render_candidate_fragment(CandidateFragment(resolution, "CHARACTER"))

        self.assertIn("別表記: +", app.candidate_tree.rows["candidate-1"]["candidates"])
        self.assertEqual(app.candidate_tree.rows["candidate-1"]["status"], "候補確定")
        exported = app.build_received_data_export()
        self.assertIn("| aliases |", exported)
        self.assertIn("| + | PROSIGN |", exported)

    def test_user_can_select_a_candidate_and_result_is_recomputed(self):
        app = self.make_app()
        fragment, latin, wabun = self.make_fragment()
        app._render_candidate_fragment(fragment)
        app.candidate_tree.selected = ("candidate-1",)

        app.on_candidate_row_selected()
        self.assertEqual(len(app.candidate_listbox.items), 2)
        app.candidate_listbox.selected = (1,)
        app.confirm_candidate_selection()

        self.assertIs(
            app.candidate_records["candidate-1"]["selected"], wabun
        )
        self.assertEqual(
            app.candidate_tree.rows["candidate-1"]["status"],
            "利用者選択",
        )
        self.assertEqual(app.result_area.value, "ル")

    def test_export_contains_physical_code_all_candidates_selection_and_result(self):
        app = self.make_app()
        fragment, latin, wabun = self.make_fragment()
        app._render_candidate_fragment(fragment)
        app.candidate_records["candidate-1"]["selected"] = wabun
        app.result_area.value = "ル"

        exported = app.build_received_data_export()

        self.assertIn("| 受信モード | 和文（アマチュア連接） |", exported)
        self.assertIn("| 受信レコード数 | 1 |", exported)
        self.assertIn("| 1 | -.--. | CHARACTER |", exported)
        self.assertIn("## 受信符号・境界・判定", exported)
        self.assertIn("| No. | 受信符号 | 境界 |", exported)
        self.assertIn("## 候補データ", exported)
        self.assertIn("| 1 | 表示候補 | -.--. |", exported)
        self.assertIn("| 1 | 全候補 | -.--. |", exported)
        self.assertIn("receiver-only:left-parenthesis", exported)
        self.assertIn("wabun:ru", exported)
        self.assertIn("INTERNATIONAL_EXTENSION", exported)
        self.assertIn("WABUN", exported)
        self.assertIn("ル [WABUN]", exported)
        self.assertIn("## 解釈結果", exported)
        self.assertIn("| ル |", exported)

    def test_copy_received_data_writes_complete_export_to_clipboard(self):
        app = self.make_app()
        fragment, latin, wabun = self.make_fragment()
        app._render_candidate_fragment(fragment)
        app.result_area.value = "〔未選択:-.--.〕"

        with mock.patch.object(self.module.messagebox, "showinfo") as showinfo:
            app.copy_received_data()

        app.clipboard_clear.assert_called_once_with()
        copied = app.clipboard_append.call_args[0][0]
        self.assertIn("| 1 | -.--. | CHARACTER |", copied)
        self.assertIn("| 1 | 全候補 | -.--. |", copied)
        self.assertIn("wabun:ru", copied)
        self.assertIn("〔未選択:-.--.〕", copied)
        app.update.assert_called_once_with()
        showinfo.assert_called_once()

    def test_clear_received_data_clears_all_receive_state_after_confirmation(self):
        app = self.make_app()
        fragment, latin, wabun = self.make_fragment()
        app._render_candidate_fragment(fragment)
        app.text_area.value = "受信ログ"
        app.result_area.value = "〔未選択:-.--.〕"

        with mock.patch.object(self.module.messagebox, "askyesno", return_value=True):
            app.clear_received_data()

        self.assertEqual(app.candidate_records, {})
        self.assertEqual(app.candidate_tree.rows, {})
        self.assertEqual(app.candidate_listbox.items, [])
        self.assertEqual(app.result_area.value, "")
        self.assertEqual(app.text_area.value, "")
        app.decoder_core.reset.assert_called_once_with()
        self.assertEqual(app.clear_received_data_button.state, self.module.tk.DISABLED)

    def test_clear_received_data_keeps_state_when_confirmation_is_cancelled(self):
        app = self.make_app()
        fragment, latin, wabun = self.make_fragment()
        app._render_candidate_fragment(fragment)
        app.text_area.value = "受信ログ"

        with mock.patch.object(self.module.messagebox, "askyesno", return_value=False):
            app.clear_received_data()

        self.assertEqual(len(app.candidate_records), 1)
        self.assertEqual(app.text_area.value, "受信ログ")
        app.decoder_core.reset.assert_not_called()

    def test_clear_received_data_is_blocked_while_decoding(self):
        app = self.make_app()
        app.is_decoding = True

        with mock.patch.object(self.module.messagebox, "askyesno") as askyesno:
            app.clear_received_data()

        askyesno.assert_not_called()
        app.decoder_core.reset.assert_not_called()

    def test_confirmed_hore_transition_updates_visible_receive_mode(self):
        app = self.make_app()
        app.receive_mode_variable = FakeVariable("欧文")
        hore = MorseEntry(
            "amateur-wabun:control:hore", "-..---", "[ホレ]",
            "APPLICATION_CONTROL", "CONTROL",
        )
        resolution = CandidateResolution(
            raw_code="-..---",
            original_candidates=(hore,),
            filtered_candidates=(hore,),
            active_namespaces=("INTERNATIONAL", "APPLICATION_CONTROL"),
            active_profile=None,
            active_state=None,
            status="CONFIRMED",
        )

        app._render_candidate_fragment(
            CandidateFragment(
                resolution,
                "CHARACTER",
                "和文（アマチュア連接）",
            )
        )

        self.assertEqual(
            app.receive_mode_variable.get(),
            "和文（アマチュア連接）",
        )
        self.assertEqual(
            app.receive_mode_combobox.state,
            self.module.tk.DISABLED,
        )

    def test_automatic_rata_return_unlocks_mode_selector_without_selecting_candidate(self):
        app = self.make_app()
        app.receive_session.wabun_interval_open = True
        app.receive_session.wabun_interval_started = True
        rata = MorseEntry(
            "amateur-wabun:control:rata", "...-.", "[ラタ]",
            "APPLICATION_CONTROL", "CONTROL",
        )
        understood = MorseEntry(
            "prosign:UNDERSTOOD", "...-.", "Understood",
            "PROSIGN", "CONTROL",
        )
        resolution = CandidateResolution(
            raw_code="...-.",
            original_candidates=(rata, understood),
            filtered_candidates=(rata, understood),
            active_namespaces=("APPLICATION_CONTROL", "PROSIGN"),
            active_profile=PROFILE_AMATEUR_JOINED,
            active_state=None,
            status=STATUS_AMBIGUOUS,
        )

        app._render_candidate_fragment(
            CandidateFragment(resolution, "CHARACTER", "欧文")
        )

        self.assertEqual(app.receive_mode_variable.get(), "欧文")
        self.assertEqual(app.receive_mode_combobox.state, "readonly")
        self.assertIsNone(app.candidate_records["candidate-1"]["selected"])
        self.assertFalse(app.receive_session.wabun_interval_open)

    def test_uncertain_hore_fragment_does_not_update_visible_receive_mode(self):
        app = self.make_app()
        app.receive_mode_variable = FakeVariable("欧文")
        hore = MorseEntry(
            "amateur-wabun:control:hore", "-..---", "[ホレ]",
            "APPLICATION_CONTROL", "CONTROL",
        )
        resolution = CandidateResolution(
            raw_code="-..---",
            original_candidates=(hore,),
            filtered_candidates=(hore,),
            active_namespaces=("INTERNATIONAL", "APPLICATION_CONTROL"),
            active_profile=None,
            active_state=None,
            status="CONFIRMED",
        )

        app._render_candidate_fragment(
            CandidateFragment(
                resolution,
                "CHARACTER",
                "和文（アマチュア連接）",
            ),
            uncertain=True,
        )

        self.assertEqual(app.receive_mode_variable.get(), "欧文")

    def test_uncertain_audio_is_not_marked_as_certain_after_user_selection(self):
        app = self.make_app()
        fragment, latin, wabun = self.make_fragment()
        app._render_candidate_fragment(fragment, uncertain=True)
        app.candidate_tree.selected = ("candidate-1",)

        app.on_candidate_row_selected()
        app.candidate_listbox.selected = (1,)
        app.confirm_candidate_selection()

        record = app.candidate_records["candidate-1"]
        self.assertTrue(record["uncertain"])
        self.assertIn("受信不確実", app.result_area.value)
        self.assertEqual(
            app.candidate_tree.rows["candidate-1"]["status"],
            "受信不確実（候補選択）",
        )


if __name__ == "__main__":
    unittest.main()
