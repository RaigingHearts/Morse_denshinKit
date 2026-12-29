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

    def test_finish_decoding_joins_completed_worker_and_flushes_final_character(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        thread = FakeThread(alive=False)
        app.audio_thread = thread
        app._worker_finished = True
        app._closing = False
        app.is_decoding = True
        app.stop_event = FakeEvent()
        app.decoder_core = mock.Mock()
        final_fragment = object()
        app.decoder_core.flush_candidates.return_value = final_fragment
        app._render_candidate_fragment = mock.Mock()
        app.text_area = FakeWidget()
        app.start_button = FakeWidget()
        app.stop_button = FakeWidget()
        app.receive_mode_combobox = FakeWidget()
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
        app._render_candidate_fragment.assert_called_once_with(final_fragment)
        self.assertEqual(app.start_button.config_calls[-1]["state"], self.module.tk.NORMAL)
        self.assertEqual(app.stop_button.config_calls[-1]["state"], self.module.tk.DISABLED)
        self.assertEqual(app.receive_mode_combobox.config_calls[-1]["state"], "readonly")
        app.decoder_core.flush_candidates.assert_called_once_with()

    def test_close_during_decode_defers_destroy_until_worker_finishes(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app._closing = False
        app.audio_thread = FakeThread(alive=True)
        app.stop_event = FakeEvent()
        app.start_button = FakeWidget()
        app.stop_button = FakeWidget()
        app.destroy = mock.Mock()

        app.on_closing()

        self.assertTrue(app._closing)
        self.assertTrue(app.stop_event.is_set_value)
        app.destroy.assert_not_called()
        self.assertEqual(app.start_button.config_calls[-1]["state"], self.module.tk.DISABLED)
        self.assertEqual(app.stop_button.config_calls[-1]["state"], self.module.tk.DISABLED)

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

    def test_idle_timeout_preserves_unknown_sequence_marker(self):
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

    def test_overflow_does_not_duplicate_unknown_sequence_marker(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app.decoder_core = mock.Mock()
        app.decoder_core.flush_candidates.return_value = None
        app.output_queue = queue.Queue()

        app._handle_input_overflow()

        self.assertEqual(
            app.output_queue.get_nowait(),
            "警告: オーディオ入力がオーバーフローしました\n",
        )

    def test_overflow_without_pending_character_only_warns(self):
        app = self.module.MorseDecoderApp.__new__(self.module.MorseDecoderApp)
        app.decoder_core = mock.Mock()
        app.decoder_core.flush_candidates.return_value = None
        app.output_queue = queue.Queue()

        app._handle_input_overflow()

        self.assertEqual(
            app.output_queue.get_nowait(),
            "警告: オーディオ入力がオーバーフローしました\n",
        )
        self.assertTrue(app.output_queue.empty())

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


if __name__ == "__main__":
    unittest.main()
