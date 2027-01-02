"""Regression tests for the decoder GUI/worker lifecycle."""

import ast
import queue
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
DECODER_PATH = ROOT / "morse_decoader" / "main.py"


def load_decoder_module():
    numpy_stub = types.ModuleType("numpy")
    sounddevice_stub = types.ModuleType("sounddevice")

    class PortAudioError(Exception):
        pass

    sounddevice_stub.PortAudioError = PortAudioError
    sounddevice_stub.InputStream = mock.Mock()

    with mock.patch.object(sys, "path", [str(ROOT)] + sys.path):
        with mock.patch.dict(
            sys.modules,
            {"numpy": numpy_stub, "sounddevice": sounddevice_stub},
        ):
            spec = importlib.util.spec_from_file_location(
                "morse_decoder_gui_under_test", DECODER_PATH
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    return module


class FakeWidget:
    def __init__(self):
        self.config_calls = []
        self.insert_calls = []
        self.see_calls = []

    def config(self, **kwargs):
        self.config_calls.append(kwargs)

    def insert(self, index, text):
        self.insert_calls.append((index, text))

    def see(self, index):
        self.see_calls.append(index)

    def get(self, start, end):
        return "".join(text for _, text in self.insert_calls)


class FakeEvent:
    def __init__(self):
        self.is_set_value = False

    def set(self):
        self.is_set_value = True


class FakeThread:
    def __init__(self, alive=False):
        self.alive = alive
        self.join_calls = 0

    def is_alive(self):
        return self.alive

    def join(self):
        self.join_calls += 1


class DecoderWorkerSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_decoder_module()
        tree = ast.parse(DECODER_PATH.read_text(encoding="utf-8"))
        app_class = next(
            node for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == "MorseDecoderApp"
        )
        cls.methods = {
            node.name: node for node in app_class.body
            if isinstance(node, ast.FunctionDef)
        }

    def test_audio_worker_never_calls_tk_or_schedules_callbacks(self):
        worker = self.methods["process_audio"]
        attributes = {
            node.attr for node in ast.walk(worker)
            if isinstance(node, ast.Attribute)
        }
        self.assertNotIn("after", attributes)
        self.assertNotIn("text_area", attributes)
        self.assertNotIn("showerror", attributes)
        self.assertIn("output_queue", attributes)
        self.assertIn("_AUDIO_THREAD_FINISHED", {
            node.id for node in ast.walk(worker) if isinstance(node, ast.Name)
        })

    def test_stop_request_does_not_join_or_discard_live_worker(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        thread = FakeThread(alive=True)
        app.is_decoding = True
        app.audio_thread = thread
        app.stop_event = FakeEvent()
        app.stop_button = FakeWidget()
        app.status_label = FakeWidget()

        app.stop_decoding()

        self.assertTrue(app.stop_event.is_set_value)
        self.assertIs(app.audio_thread, thread)
        self.assertTrue(app.is_decoding)
        self.assertEqual(thread.join_calls, 0)
        self.assertEqual(app.stop_button.config_calls[-1]["state"], self.module.tk.DISABLED)

    def test_finish_decoding_joins_completed_worker_and_restores_gui_state(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        thread = FakeThread(alive=False)
        app.audio_thread = thread
        app._worker_finished = True
        app._closing = False
        app.is_decoding = True
        app.stop_event = FakeEvent()
        app.decoder_core = mock.Mock()
        app._render_candidate_fragment = mock.Mock()
        app.candidate_records = {}
        app.text_area = FakeWidget()
        app.start_button = FakeWidget()
        app.stop_button = FakeWidget()
        app.receive_mode_combobox = FakeWidget()
        app.clear_received_data_button = FakeWidget()
        app.update_status_label = mock.Mock()

        app._finish_decoding()

        self.assertEqual(thread.join_calls, 1)
        self.assertIsNone(app.audio_thread)
        self.assertFalse(app.is_decoding)
        self.assertTrue(app.stop_event.is_set_value)
        self.assertEqual(
            [text for _, text in app.text_area.insert_calls],
            ["\n--- デコード停止 ---\n"],
        )
        self.assertEqual(app.start_button.config_calls[-1]["state"], self.module.tk.NORMAL)
        self.assertEqual(app.stop_button.config_calls[-1]["state"], self.module.tk.DISABLED)
        self.assertEqual(app.receive_mode_combobox.config_calls[-1]["state"], "readonly")
        self.assertEqual(
            app.clear_received_data_button.config_calls[-1]["state"],
            self.module.tk.NORMAL,
        )
        # The worker queues the interrupted fragment as uncertain before its
        # completion marker; GUI cleanup must not flush or render it again.
        app.decoder_core.flush_candidates.assert_not_called()
        app._render_candidate_fragment.assert_not_called()

    def test_close_during_decode_defers_destroy_until_worker_finishes(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app._closing = False
        app.audio_thread = FakeThread(alive=True)
        app.stop_event = FakeEvent()
        app.start_button = FakeWidget()
        app.stop_button = FakeWidget()
        app.receive_mode_combobox = FakeWidget()
        app.destroy = mock.Mock()

        app.on_closing()

        self.assertTrue(app._closing)
        self.assertTrue(app.stop_event.is_set_value)
        app.destroy.assert_not_called()
        self.assertEqual(app.start_button.config_calls[-1]["state"], self.module.tk.DISABLED)
        self.assertEqual(app.stop_button.config_calls[-1]["state"], self.module.tk.DISABLED)
        self.assertEqual(app.receive_mode_combobox.config_calls[-1]["state"], self.module.tk.DISABLED)

    def test_close_while_idle_destroys_immediately(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app._closing = False
        app.audio_thread = None
        app.destroy = mock.Mock()

        app.on_closing()

        app.destroy.assert_called_once_with()


    def test_idle_timeout_flushes_valid_character_without_uncertainty_marker(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app.decoder_core = mock.Mock()
        fragment = object()
        app.decoder_core.flush_candidates.return_value = fragment
        app.output_queue = queue.Queue()

        app._flush_idle_character()

        message = app.output_queue.get_nowait()
        self.assertIs(message[0], self.module._CANDIDATE_MESSAGE)
        self.assertIs(message[1], fragment)
        self.assertFalse(message[2])
        self.assertTrue(app.output_queue.empty())
        app.decoder_core.flush_candidates.assert_called_once_with()

    def test_idle_timeout_with_no_pending_sequence_emits_nothing(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app.decoder_core = mock.Mock()
        app.decoder_core.flush_candidates.return_value = None
        app.output_queue = queue.Queue()

        app._flush_idle_character()

        self.assertTrue(app.output_queue.empty())
        app.decoder_core.flush_candidates.assert_called_once_with()

    def test_overflow_flushes_pending_character_as_uncertain_and_warns(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app.decoder_core = mock.Mock()
        fragment = object()
        app.decoder_core.flush_candidates.return_value = fragment
        app.output_queue = queue.Queue()

        app._handle_input_overflow()

        message = app.output_queue.get_nowait()
        self.assertIs(message[0], self.module._CANDIDATE_MESSAGE)
        self.assertIs(message[1], fragment)
        self.assertTrue(message[2])
        self.assertEqual(
            app.output_queue.get_nowait(),
            "警告: オーディオ入力がオーバーフローしました\n",
        )
        app.decoder_core.flush_candidates.assert_called_once_with()

    def test_overflow_with_no_pending_sequence_only_warns(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app.decoder_core = mock.Mock()
        app.decoder_core.flush_candidates.return_value = None
        app.output_queue = queue.Queue()

        app._handle_input_overflow()

        self.assertEqual(
            app.output_queue.get_nowait(),
            "警告: オーディオ入力がオーバーフローしました\n",
        )

    def test_input_device_is_selected_and_passed_to_both_streams(self):
        source = DECODER_PATH.read_text(encoding="utf-8")
        self.assertNotIn("INPUT_DEVICE_INDEX", source)
        self.assertNotIn("sd.default.device", source)
        self.assertIn("device=selected_device", source)
        self.assertIn("device=device", source)
        self.assertIn("refresh_input_devices", source)

    def test_audio_worker_uses_pcm_sample_positions_not_wall_clock(self):
        worker = self.methods["process_audio"]
        attributes = {
            node.attr for node in ast.walk(worker)
            if isinstance(node, ast.Attribute)
        }
        names = {
            node.id for node in ast.walk(worker)
            if isinstance(node, ast.Name)
        }
        self.assertIn("PcmSignalTracker", names)
        self.assertNotIn("monotonic", attributes)

    def test_audio_chunk_size_is_small_enough_for_short_dits(self):
        self.assertEqual(self.module.CHUNK_SIZE, 256)
        self.assertLess(self.module.CHUNK_SIZE / self.module.SAMPLE_RATE, 0.006)
        self.assertEqual(self.module.STREAM_BLOCK_SIZE, 512)


    def test_audio_worker_reports_stream_latency_and_processing_budget_on_overflow(self):
        worker = self.methods["process_audio"]
        names = {
            node.id for node in ast.walk(worker) if isinstance(node, ast.Name)
        }
        attributes = {
            node.attr for node in ast.walk(worker) if isinstance(node, ast.Attribute)
        }
        self.assertIn("time", names)
        self.assertIn("perf_counter", attributes)
        self.assertIn("latency", attributes)
        self.assertIn("blocksize", attributes)
        source = DECODER_PATH.read_text(encoding="utf-8")
        self.assertIn("入力オーバーフロー診断", source)
        self.assertIn("最大解析処理", source)

    def test_stream_reads_two_analysis_chunks_per_device_block(self):
        worker = self.methods["process_audio"]
        calls = [
            node for node in ast.walk(worker)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "read"
        ]
        self.assertEqual(len(calls), 1)
        self.assertIsInstance(calls[0].args[0], ast.Name)
        self.assertEqual(calls[0].args[0].id, "STREAM_BLOCK_SIZE")
        source = DECODER_PATH.read_text(encoding="utf-8")
        self.assertIn("range(0, len(audio_buffer), CHUNK_SIZE)", source)
        self.assertIn("audio_buffer[chunk_start:chunk_start + CHUNK_SIZE]", source)



class DecoderNumericPresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_decoder_module()

    def test_ordinary_digit_width_tracks_hore_and_rata_text_space_transitions(self):
        module = self.module
        app = module.MorseDecoderApp.__new__(module.MorseDecoderApp)
        catalog = module.build_receiver_catalog()
        core = module.MorseDecoderCore(
            catalog=catalog,
            active_namespaces=module.INTERNATIONAL_RECEIVE_NAMESPACES,
            mode_transitions={
                "amateur-wabun:control:hore": (
                    module.AMATEUR_WABUN_RECEIVE_NAMESPACES,
                    module.PROFILE_AMATEUR_JOINED,
                    "和文（アマチュア連接）",
                ),
                "amateur-wabun:control:rata": (
                    module.INTERNATIONAL_RECEIVE_NAMESPACES,
                    None,
                    "欧文",
                    (module.PROFILE_AMATEUR_JOINED,),
                    True,
                ),
            },
        )

        hore = core._resolve_candidate_fragment("-..---", "CHARACTER")
        self.assertEqual(hore.mode_transition, "和文（アマチュア連接）")
        wabun = core._resolve_candidate_fragment(".----", "CHARACTER")
        self.assertEqual(wabun.resolution.status, module.STATUS_CONFIRMED)
        self.assertEqual(wabun.resolution.filtered_candidates[0].value, "1")
        self.assertEqual(
            app._entry_output(wabun.resolution.filtered_candidates[0], wabun.resolution),
            "１",
        )
        self.assertEqual(
            app._entry_label(wabun.resolution.filtered_candidates[0], wabun.resolution)
            .split(" [", 1)[0],
            "１",
        )

        rata = core._resolve_candidate_fragment("...-.", "CHARACTER")
        self.assertEqual(rata.mode_transition, "欧文")
        international = core._resolve_candidate_fragment(".----", "CHARACTER")
        self.assertEqual(international.resolution.status, module.STATUS_CONFIRMED)
        self.assertEqual(international.resolution.filtered_candidates[0].value, "1")
        self.assertEqual(
            app._entry_output(
                international.resolution.filtered_candidates[0],
                international.resolution,
            ),
            "1",
        )

    def test_abbreviated_wabun_digit_output_is_fullwidth(self):
        module = self.module
        app = module.MorseDecoderApp.__new__(module.MorseDecoderApp)
        catalog = module.build_receiver_catalog()
        resolution = catalog.resolve(
            "....-",
            active_namespaces=module.AMATEUR_WABUN_ABBREVIATED_NUMERIC_RECEIVE_NAMESPACES,
            active_profile=module.PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
        )
        numeric = next(
            entry for entry in resolution.filtered_candidates
            if entry.entry_id == "wabun-abbreviated-numeric:4"
        )
        self.assertEqual(app._entry_output(numeric, resolution), "４")


class DecoderModeSelectionLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_decoder_module()

    def test_queued_mode_change_waits_for_current_character_boundary(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app.receive_mode_requests = queue.Queue()
        app.receive_mode_requests.put("和文（アマチュア連接）")
        app._pending_receive_mode = None
        app.decoder_core = mock.Mock()
        app.decoder_core.current_sequence = "."
        app.output_queue = queue.Queue()
        tracker = mock.Mock()
        tracker.state = self.module.PcmSignalTracker.SILENCE

        self.assertFalse(app._apply_pending_receive_mode_if_boundary(tracker))
        self.assertEqual(app._pending_receive_mode, "和文（アマチュア連接）")
        app.decoder_core.current_sequence = ""
        self.assertTrue(app._apply_pending_receive_mode_if_boundary(tracker))
        self.assertEqual(
            app.decoder_core.active_profile, self.module.PROFILE_AMATEUR_JOINED
        )

    def test_queued_mode_change_can_apply_at_completed_silence_boundary(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app.receive_mode_requests = queue.Queue()
        app.receive_mode_requests.put("和文（アマチュア連接）")
        app._pending_receive_mode = None
        app.decoder_core = mock.Mock()
        app.decoder_core.current_sequence = ""
        app.output_queue = queue.Queue()
        tracker = mock.Mock()
        tracker.state = self.module.PcmSignalTracker.SOUND

        self.assertTrue(
            app._apply_pending_receive_mode_if_boundary(
                tracker, boundary_reached=True
            )
        )
        self.assertEqual(
            app.decoder_core.active_profile, self.module.PROFILE_AMATEUR_JOINED
        )

    def test_deferred_profile_change_applies_after_worker_stops(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app.receive_mode_requests = queue.Queue()
        app.receive_mode_requests.put("和文（数字略体）")
        app._pending_receive_mode = None
        app.decoder_core = mock.Mock()
        app.receive_mode_variable = mock.Mock()

        app._apply_queued_receive_mode_after_worker()

        self.assertEqual(
            app.decoder_core.active_profile,
            self.module.PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
        )
        app.receive_mode_variable.set.assert_called_once_with("和文（数字略体）")

    def test_confirmed_control_transition_discards_queued_manual_mode_change(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app.receive_mode_requests = queue.Queue()
        app.receive_mode_requests.put("欧文")
        app._pending_receive_mode = "和文（数字略体）"

        app._discard_pending_receive_mode_requests()

        self.assertIsNone(app._pending_receive_mode)
        self.assertTrue(app.receive_mode_requests.empty())

    def test_mode_selector_is_locked_only_during_signal_controlled_wabun_interval(self):
        source = DECODER_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        app_class = next(
            node for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == "MorseDecoderApp"
        )
        methods = {
            node.name: node for node in app_class.body
            if isinstance(node, ast.FunctionDef)
        }
        start_source = ast.get_source_segment(source, methods["start_decoding"])
        render_source = ast.get_source_segment(
            source, methods["_render_candidate_fragment"]
        )
        finish_source = ast.get_source_segment(
            source, methods["_finish_decoding"]
        )
        self.assertIn('self.receive_mode_combobox.config(state="readonly")', start_source)
        self.assertIn('state=(', render_source)
        self.assertIn('tk.DISABLED', render_source)
        self.assertIn('fragment.mode_transition != "欧文"', render_source)
        self.assertIn('else "readonly"', render_source)
        self.assertIn('self.receive_mode_combobox.config(state="readonly")', finish_source)

    def test_manual_profile_change_is_queued_during_decode(self):
        source = DECODER_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        app_class = next(
            node for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == "MorseDecoderApp"
        )
        handler = next(
            node for node in app_class.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "on_receive_mode_changed"
        )
        attributes = {
            node.attr for node in ast.walk(handler)
            if isinstance(node, ast.Attribute)
        }
        self.assertIn("receive_mode_requests", attributes)
        self.assertIn("self.receive_mode_requests.put(selected_mode)", source)


class DecoderCompositeModeTransitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_decoder_module()

    def test_ambiguous_rata_preserves_candidates_and_returns_to_international(self):
        module = self.module
        core = module.MorseDecoderCore(
            catalog=module.build_receiver_catalog(),
            active_namespaces=module.INTERNATIONAL_RECEIVE_NAMESPACES,
            mode_transitions={
                "amateur-wabun:control:hore": (
                    module.AMATEUR_WABUN_RECEIVE_NAMESPACES,
                    module.PROFILE_AMATEUR_JOINED,
                    "和文（アマチュア連接）",
                ),
                "amateur-wabun:control:rata": (
                    module.INTERNATIONAL_RECEIVE_NAMESPACES,
                    None,
                    "欧文",
                    (module.PROFILE_AMATEUR_JOINED,),
                    True,
                ),
            },
        )

        hore = core._resolve_candidate_fragment("-..---", "CHARACTER")
        self.assertEqual(hore.mode_transition, "和文（アマチュア連接）")
        self.assertEqual(core.active_profile, module.PROFILE_AMATEUR_JOINED)

        rata = core._resolve_candidate_fragment("...-.", "CHARACTER")
        candidate_ids = {entry.entry_id for entry in rata.resolution.filtered_candidates}
        self.assertIn("amateur-wabun:control:rata", candidate_ids)
        self.assertIn("prosign:UNDERSTOOD", candidate_ids)
        self.assertEqual(rata.resolution.status, "AMBIGUOUS")
        self.assertEqual(rata.mode_transition, "欧文")
        self.assertEqual(core.active_namespaces, module.INTERNATIONAL_RECEIVE_NAMESPACES)
        self.assertIsNone(core.active_profile)

        session = module.CompositeReceiveSessionState()
        session.record(hore)
        rata_event = session.record(rata)
        self.assertEqual(rata_event.event_type, module.RECEIVE_EVENT_RATA_AUTO_RETURN)
        self.assertFalse(session.wabun_interval_open)
        self.assertEqual(session.wabun_interval_end_reason, "rata")

        following = core._resolve_candidate_fragment("-...-", "CHARACTER")
        following_ids = {entry.entry_id for entry in following.resolution.filtered_candidates}
        self.assertIn("international-extension:=", following_ids)
        self.assertIn("prosign:UNDERSTOOD", candidate_ids)
        self.assertNotIn("amateur-wabun:メ", following_ids)

    def test_manual_wabun_profile_does_not_enable_rata_auto_return(self):
        module = self.module
        cases = (
            (
                module.AMATEUR_WABUN_RECEIVE_NAMESPACES,
                module.PROFILE_AMATEUR_JOINED,
            ),
            (
                module.AMATEUR_WABUN_ABBREVIATED_NUMERIC_RECEIVE_NAMESPACES,
                module.PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
            ),
        )
        for namespaces, profile in cases:
            with self.subTest(profile=profile):
                core = module.MorseDecoderCore(
                    catalog=module.build_receiver_catalog(),
                    active_namespaces=namespaces,
                    active_profile=profile,
                    mode_transitions={
                        "amateur-wabun:control:hore": (
                            module.AMATEUR_WABUN_RECEIVE_NAMESPACES,
                            module.PROFILE_AMATEUR_JOINED,
                            "和文（アマチュア連接）",
                        ),
                        "amateur-wabun:control:rata": (
                            module.INTERNATIONAL_RECEIVE_NAMESPACES,
                            None,
                            "欧文",
                            (
                                module.PROFILE_AMATEUR_JOINED,
                                module.PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
                            ),
                            True,
                        ),
                    },
                )

                rata = core._resolve_candidate_fragment("...-.", "CHARACTER")
                candidate_ids = {
                    entry.entry_id for entry in rata.resolution.filtered_candidates
                }
                self.assertIn("amateur-wabun:control:rata", candidate_ids)
                self.assertIn("prosign:UNDERSTOOD", candidate_ids)
                self.assertIsNone(rata.mode_transition)
                self.assertEqual(core.active_namespaces, namespaces)
                self.assertEqual(core.active_profile, profile)
                self.assertFalse(core._wabun_interval_open)

                event = module.CompositeReceiveSessionState().record(rata)
                self.assertEqual(
                    event.event_type,
                    module.RECEIVE_EVENT_RATA_WITHOUT_CONFIRMED_HORE,
                )

    def test_two_complete_hore_rata_cycles_preserve_live_numeric_text_space(self):
        module = self.module
        app = module.MorseDecoderApp.__new__(module.MorseDecoderApp)
        core = module.MorseDecoderCore(
            catalog=module.build_receiver_catalog(),
            active_namespaces=module.INTERNATIONAL_RECEIVE_NAMESPACES,
            mode_transitions={
                "amateur-wabun:control:hore": (
                    module.AMATEUR_WABUN_RECEIVE_NAMESPACES,
                    module.PROFILE_AMATEUR_JOINED,
                    "和文（アマチュア連接）",
                ),
                "amateur-wabun:control:rata": (
                    module.INTERNATIONAL_RECEIVE_NAMESPACES,
                    None,
                    "欧文",
                    (
                        module.PROFILE_AMATEUR_JOINED,
                        module.PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
                    ),
                    True,
                ),
            },
        )
        session = module.CompositeReceiveSessionState()
        trace = (
            ("-", "CHARACTER"),
            (".", "CHARACTER"),
            ("...", "CHARACTER"),
            ("-", "WORD"),
            (".----", "CHARACTER"),
            ("..---", "CHARACTER"),
            ("...--", "WORD"),
            ("-..---", "WORD"),
            (".-.--", "CHARACTER"),
            ("---.-", "CHARACTER"),
            ("..-..", "WORD"),
            (".----", "CHARACTER"),
            ("..---", "CHARACTER"),
            ("...--", "WORD"),
            ("...-.", "WORD"),
            ("....-", "CHARACTER"),
            (".....", "CHARACTER"),
            ("-....", "WORD"),
            ("-...-", "WORD"),
            ("-..---", "WORD"),
            ("....-", "CHARACTER"),
            (".....", "CHARACTER"),
            ("-....", "WORD"),
            (".-.--", "CHARACTER"),
            ("..", "CHARACTER"),
            ("---.-", "WORD"),
            ("...-.", "WORD"),
            (".-.-.", "FINAL"),
        )

        fragments = []
        events = []
        for code, boundary in trace:
            fragment = core._resolve_candidate_fragment(code, boundary)
            fragments.append(fragment)
            events.append(session.record(fragment))

        self.assertEqual(len(fragments), 28)
        self.assertEqual(
            tuple(fragment.resolution.status for fragment in fragments[14:15]),
            (module.STATUS_AMBIGUOUS,),
        )
        self.assertEqual(
            tuple(fragment.resolution.status for fragment in fragments[26:27]),
            (module.STATUS_AMBIGUOUS,),
        )
        for index in (14, 26):
            candidate_ids = {
                entry.entry_id
                for entry in fragments[index].resolution.filtered_candidates
            }
            self.assertEqual(
                candidate_ids,
                {"amateur-wabun:control:rata", "prosign:UNDERSTOOD"},
            )
            self.assertEqual(
                events[index].event_type,
                module.RECEIVE_EVENT_RATA_AUTO_RETURN,
            )

        self.assertEqual(
            events[7].event_type,
            module.RECEIVE_EVENT_HORE_CONFIRMED,
        )
        self.assertEqual(
            events[19].event_type,
            module.RECEIVE_EVENT_HORE_CONFIRMED,
        )
        self.assertEqual(
            tuple(
                app._entry_output(
                    fragments[index].resolution.filtered_candidates[0],
                    fragments[index].resolution,
                )
                for index in (4, 5, 6, 11, 12, 13, 15, 16, 17, 20, 21, 22)
            ),
            ("1", "2", "3", "１", "２", "３", "4", "5", "6", "４", "５", "６"),
        )
        self.assertEqual(
            fragments[18].resolution.filtered_candidates[0].value,
            "=",
        )
        self.assertEqual(
            tuple(
                fragments[index].resolution.filtered_candidates[0].value
                for index in (23, 24, 25)
            ),
            ("テ", "゛", "ス"),
        )
        self.assertEqual(
            fragments[27].resolution.filtered_candidates[0].entry_id,
            "prosign:AR",
        )
        self.assertEqual(
            core.active_namespaces,
            module.INTERNATIONAL_RECEIVE_NAMESPACES,
        )
        self.assertFalse(session.wabun_interval_open)
        self.assertEqual(session.wabun_interval_end_reason, "rata")

    def test_uncertain_rata_does_not_trigger_automatic_return(self):
        module = self.module
        core = module.MorseDecoderCore(
            catalog=module.build_receiver_catalog(),
            active_namespaces=module.AMATEUR_WABUN_RECEIVE_NAMESPACES,
            active_profile=module.PROFILE_AMATEUR_JOINED,
            mode_transitions={
                "amateur-wabun:control:rata": (
                    module.INTERNATIONAL_RECEIVE_NAMESPACES,
                    None,
                    "欧文",
                    (module.PROFILE_AMATEUR_JOINED,),
                ),
            },
        )
        fragment = core._resolve_candidate_fragment(
            "...-.", "FINAL", allow_mode_transition=False
        )
        self.assertIsNone(fragment.mode_transition)
        self.assertEqual(core.active_profile, module.PROFILE_AMATEUR_JOINED)


if __name__ == "__main__":
    unittest.main()
