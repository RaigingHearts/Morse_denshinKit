"""Behavioral tests for the Tkinter playback lifecycle without opening a GUI."""

import importlib.util
import queue
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "morse_sound_generator"


def load_tk_module():
    """Load tk_main with audio dependencies stubbed; no display or audio device is used."""
    numpy_stub = types.ModuleType("numpy")
    sounddevice_stub = types.ModuleType("sounddevice")
    with mock.patch.object(sys, "path", [str(ROOT), str(PACKAGE_DIR)] + sys.path):
        with mock.patch.dict(
            sys.modules,
            {"numpy": numpy_stub, "sounddevice": sounddevice_stub},
        ):
            spec = importlib.util.spec_from_file_location(
                "morse_tk_main_under_test", PACKAGE_DIR / "tk_main.py"
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    return module


class FakeWidget:
    def __init__(self):
        self.config_calls = []
        self.deleted = []

    def config(self, **kwargs):
        self.config_calls.append(kwargs)

    def delete(self, *args):
        self.deleted.append(args)


class FakeMaster:
    def __init__(self):
        self.after_calls = []
        self.destroy_calls = 0

    def after(self, delay, callback):
        self.after_calls.append((delay, callback))

    def destroy(self):
        self.destroy_calls += 1


class FakeThread:
    def __init__(self, alive):
        self.alive = alive

    def is_alive(self):
        return self.alive


class TkinterPlaybackLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_tk_module()

    def make_app(self):
        app = self.module.MorseTelegraphApp.__new__(
            self.module.MorseTelegraphApp
        )
        app.master = FakeMaster()
        app.text_area = FakeWidget()
        app.play_button = FakeWidget()
        app._playback_results = queue.Queue()
        app._playback_thread = FakeThread(False)
        app._closing = False
        app._enable_buttons = mock.Mock()
        return app

    def test_success_reenables_controls_and_clears_text_on_gui_thread(self):
        app = self.make_app()
        app._playback_results.put((True, None))

        app._poll_playback_results()

        self.assertEqual(app.text_area.config_calls, [{"state": self.module.tk.NORMAL}])
        self.assertEqual(app.text_area.deleted, [("1.0", self.module.tk.END)])
        app._enable_buttons.assert_called_once_with()
        self.assertIsNone(app._playback_thread)
        self.assertEqual(len(app.master.after_calls), 1)
        self.assertEqual(app.master.after_calls[0][0], 50)

    def test_failure_reenables_controls_and_preserves_text(self):
        app = self.make_app()
        app._playback_results.put((False, "audio device failed"))

        with mock.patch.object(self.module, "show_copyable_error") as showerror:
            app._poll_playback_results()

        self.assertEqual(app.text_area.config_calls, [{"state": self.module.tk.NORMAL}])
        self.assertEqual(app.text_area.deleted, [])
        app._enable_buttons.assert_called_once_with()
        showerror.assert_called_once()
        self.assertIn("audio device failed", showerror.call_args[0][2])

    def test_close_during_playback_waits_for_worker_result(self):
        app = self.make_app()
        app._playback_thread = FakeThread(True)

        app._on_close()

        self.assertTrue(app._closing)
        self.assertEqual(app.master.destroy_calls, 0)
        self.assertEqual(len(app.play_button.config_calls), 1)

        app._playback_results.put((True, None))
        app._poll_playback_results()

        self.assertEqual(app.master.destroy_calls, 1)
        self.assertEqual(app.master.after_calls, [])

    def test_close_while_idle_destroys_window_immediately(self):
        app = self.make_app()
        app._playback_thread = None

        app._on_close()

        self.assertTrue(app._closing)
        self.assertEqual(app.master.destroy_calls, 1)


if __name__ == "__main__":
    unittest.main()


class FakeTextArea(FakeWidget):
    def __init__(self, value="CQ TEST"):
        super().__init__()
        self.value = value

    def get(self, *args):
        # Tk Text.get("1.0", tk.END) includes one mandatory final newline.
        return self.value + "\n"


class FakeContainer(FakeWidget):
    def __init__(self, children=None):
        super().__init__()
        self.children = children or []

    def winfo_children(self):
        return self.children


class FakeStringVar:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class FakeStartedThread:
    def __init__(self, target, args, **kwargs):
        self.target = target
        self.args = args
        self.kwargs = kwargs
        self.started = False

    def start(self):
        self.started = True


class TkinterPlaybackStartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_tk_module()

    def make_app(self, message="CQ TEST"):
        app = self.module.MorseTelegraphApp.__new__(
            self.module.MorseTelegraphApp
        )
        widget_names = (
            "play_button",
            "clear_button",
            "insert_my_callsign_button",
            "insert_my_callsign_no_DE_button",
            "insert_their_callsign_button",
            "select_their_callsign_optionmenu",
            "insert_my_location_button",
            "insert_their_location_button",
            "select_their_state_combobox",
            "select_their_state_button",
            "select_their_city_combobox",
            "select_their_city_button",
        )
        for name in widget_names:
            setattr(app, name, FakeWidget())
        app.text_area = FakeTextArea(message)
        app.all_phrase_buttons = [FakeWidget(), FakeWidget()]
        app.template_phrase_frame = FakeContainer([FakeWidget(), FakeWidget()])
        app._playback_thread = None
        app._closing = False
        app._playback_results = queue.Queue()
        app._enable_buttons = mock.Mock()
        return app

    def test_newline_button_uses_separate_insert_and_scroll_method(self):
        import ast

        source_path = ROOT / "morse_sound_generator" / "tk_main.py"
        module = ast.parse(source_path.read_text(encoding="utf-8"))
        app_class = next(
            node for node in module.body
            if isinstance(node, ast.ClassDef) and node.name == "MorseTelegraphApp"
        )
        methods = {
            node.name: node for node in app_class.body
            if isinstance(node, ast.FunctionDef)
        }
        insert_method = methods["insert_newline"]
        calls = [
            node.func.attr for node in ast.walk(insert_method)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        ]
        self.assertIn("insert", calls)
        self.assertIn("mark_set", calls)
        self.assertIn("see", calls)

        button = next(
            node for node in ast.walk(module)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "Button"
            and any(
                isinstance(keyword.value, ast.Attribute)
                and keyword.value.attr == "insert_newline"
                for keyword in node.keywords
                if keyword.arg == "command"
            )
        )
        self.assertIsNotNone(button)

    def test_playback_start_passes_trailing_line_break_to_worker(self):
        app = self.make_app("CQ\nTEST\n")
        thread = FakeStartedThread(None, ())

        with mock.patch.object(
            self.module.threading, "Thread", return_value=thread
        ) as thread_factory:
            with mock.patch.object(self.module.tk, "Button", FakeWidget):
                app.play_morse_message()

        self.assertEqual(
            thread_factory.call_args.kwargs["args"],
            (self.module.morse("CQ\nTEST\n", self.module.MODE_INTERNATIONAL),),
        )

    def test_message_extraction_preserves_user_line_endings(self):
        app = self.make_app("A\n\nB\n")

        self.assertEqual(app._get_message_text(), "A\n\nB\n")

    def test_message_extraction_allows_a_blank_line_as_aa_content(self):
        app = self.make_app("\n")

        self.assertEqual(app._get_message_text(), "\n")

    def test_empty_input_shows_warning_without_starting_thread(self):
        app = self.make_app("   ")
        with mock.patch.object(self.module.messagebox, "showwarning") as warning:
            with mock.patch.object(self.module.threading, "Thread") as thread:
                app.play_morse_message()

        warning.assert_called_once()
        thread.assert_not_called()
        self.assertEqual(app.text_area.config_calls, [])

    def test_wabun_mode_is_captured_before_worker_start_and_selector_is_locked(self):
        app = self.make_app("ガ")
        app.morse_mode_variable = FakeStringVar("和文（アマチュア連接）")
        app.morse_mode_combobox = FakeWidget()
        thread = FakeStartedThread(None, ())

        with mock.patch.object(
            self.module.threading, "Thread", return_value=thread
        ) as thread_factory:
            with mock.patch.object(self.module, "morse", return_value=".-"):
                with mock.patch.object(self.module.tk, "Button", FakeWidget):
                    app.play_morse_message()

        self.assertEqual(app._playback_mode, self.module.MODE_WABUN_AMATEUR_JOINED)
        thread_factory.assert_called_once_with(
            target=app._play_morse_in_thread,
            args=(".-",),
            name="morse-playback",
        )
        self.assertTrue(thread.started)
        self.assertEqual(
            app.morse_mode_combobox.config_calls,
            [{"state": self.module.tk.DISABLED}],
        )

    def test_invalid_wabun_input_is_rejected_before_worker_or_controls_change(self):
        app = self.make_app("１２３＠")
        app.morse_mode_variable = FakeStringVar("和文（アマチュア連接）")
        with mock.patch.object(self.module.threading, "Thread") as thread:
            with mock.patch.object(self.module, "show_copyable_error") as showerror:
                app.play_morse_message()

        thread.assert_not_called()
        showerror.assert_called_once()
        self.assertIs(showerror.call_args.args[0], app)
        self.assertEqual(showerror.call_args.args[1], "入力検証エラー")
        self.assertIn("＠", showerror.call_args.args[2])
        self.assertEqual(app.text_area.config_calls, [])
        self.assertEqual(app.play_button.config_calls, [])

    def test_start_disables_all_playback_related_controls(self):
        app = self.make_app()
        thread = FakeStartedThread(None, ())
        with mock.patch.object(
            self.module.threading, "Thread", return_value=thread
        ) as thread_factory:
            with mock.patch.object(self.module.tk, "Button", FakeWidget):
                app.play_morse_message()

        self.assertTrue(thread.started)
        self.assertEqual(
            thread_factory.call_args.kwargs["name"], "morse-playback"
        )
        self.assertEqual(
            thread_factory.call_args.kwargs["args"],
            (self.module.morse("CQ TEST", self.module.MODE_INTERNATIONAL),)
        )
        self.assertEqual(
            thread_factory.call_args.kwargs["target"], app._play_morse_in_thread
        )
        self.assertEqual(app.text_area.config_calls, [{"state": self.module.tk.DISABLED}])
        for name in (
            "play_button", "clear_button", "insert_my_callsign_button",
            "insert_my_callsign_no_DE_button", "insert_their_callsign_button",
            "select_their_callsign_optionmenu", "insert_my_location_button",
            "insert_their_location_button", "select_their_state_combobox",
            "select_their_state_button", "select_their_city_combobox",
            "select_their_city_button",
        ):
            self.assertEqual(
                getattr(app, name).config_calls[-1]["state"],
                self.module.tk.DISABLED,
                name,
            )
        for widget in app.all_phrase_buttons + app.template_phrase_frame.children:
            self.assertEqual(widget.config_calls[-1]["state"], self.module.tk.DISABLED)

    def test_active_playback_prevents_duplicate_start(self):
        app = self.make_app()
        app._playback_thread = FakeThread(True)
        with mock.patch.object(self.module.threading, "Thread") as thread:
            app.play_morse_message()

        thread.assert_not_called()
        self.assertEqual(app.text_area.config_calls, [])

    def test_closing_app_prevents_playback_start(self):
        app = self.make_app()
        app._closing = True
        with mock.patch.object(self.module.threading, "Thread") as thread:
            app.play_morse_message()

        thread.assert_not_called()
        self.assertEqual(app.text_area.config_calls, [])

    def test_thread_start_failure_restores_input_and_controls(self):
        app = self.make_app()
        thread = mock.Mock()
        thread.start.side_effect = RuntimeError("thread unavailable")
        with mock.patch.object(self.module.threading, "Thread", return_value=thread):
            with mock.patch.object(self.module, "show_copyable_error") as showerror:
                app.play_morse_message()

        self.assertIsNone(app._playback_thread)
        self.assertEqual(
            app.text_area.config_calls[-1],
            {"state": self.module.tk.NORMAL},
        )
        app._enable_buttons.assert_called_once_with()
        showerror.assert_called_once()
        self.assertIn("thread unavailable", showerror.call_args[0][2])


class TkinterPlaybackWorkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_tk_module()

    def make_app(self):
        app = self.module.MorseTelegraphApp.__new__(
            self.module.MorseTelegraphApp
        )
        app._playback_results = queue.Queue()
        return app

    def test_worker_uses_prevalidated_sequence_without_encoding_again(self):
        app = self.make_app()
        player = mock.Mock()
        with mock.patch.object(
            self.module, "morse", side_effect=AssertionError("worker must not encode")
        ) as encoder:
            with mock.patch.object(self.module, "MorsePlayer", return_value=player):
                with mock.patch.object(self.module, "play_morse_sequence") as play:
                    app._play_morse_in_thread(".-")

        encoder.assert_not_called()
        play.assert_called_once_with(".-", player)
        player.close.assert_called_once_with()

    def test_worker_closes_player_and_reports_success(self):
        app = self.make_app()
        player = mock.Mock()
        with mock.patch.object(self.module, "morse", return_value=".-"):
            with mock.patch.object(self.module, "MorsePlayer", return_value=player):
                with mock.patch.object(self.module, "play_morse_sequence") as play:
                    app._play_morse_in_thread(".-")

        play.assert_called_once_with(".-", player)
        player.close.assert_called_once_with()
        self.assertEqual(app._playback_results.get_nowait(), (True, None))

    def test_worker_passes_selected_output_device_to_player(self):
        app = self.make_app()
        app.output_device_index = 7
        player = mock.Mock()
        with mock.patch.object(self.module, "morse", return_value=".-"):
            with mock.patch.object(
                self.module, "MorsePlayer", return_value=player
            ) as player_factory:
                with mock.patch.object(self.module, "play_morse_sequence"):
                    app._play_morse_in_thread("A")

        player_factory.assert_called_once_with(
            self.module.SAMPLERATE, self.module.FREQUENCY, device=7
        )
        player.close.assert_called_once_with()

    def test_worker_reports_playback_error_and_still_closes_player(self):
        app = self.make_app()
        player = mock.Mock()
        with mock.patch.object(self.module, "morse", return_value=".-"):
            with mock.patch.object(self.module, "MorsePlayer", return_value=player):
                with mock.patch.object(
                    self.module, "play_morse_sequence",
                    side_effect=RuntimeError("stream write failed"),
                ):
                    app._play_morse_in_thread("A")

        player.close.assert_called_once_with()
        succeeded, error_message = app._playback_results.get_nowait()
        self.assertFalse(succeeded)
        self.assertIn("RuntimeError: stream write failed", error_message)

    def test_worker_reports_player_construction_error(self):
        app = self.make_app()
        with mock.patch.object(self.module, "morse", return_value=".-"):
            with mock.patch.object(
                self.module, "MorsePlayer",
                side_effect=RuntimeError("no output device"),
            ):
                app._play_morse_in_thread("A")

        succeeded, error_message = app._playback_results.get_nowait()
        self.assertFalse(succeeded)
        self.assertIn("RuntimeError: no output device", error_message)

    def test_worker_does_not_repeat_input_validation(self):
        app = self.make_app()
        player = mock.Mock()
        with mock.patch.object(
            self.module, "morse", side_effect=ValueError("must not run in worker")
        ) as encoder:
            with mock.patch.object(self.module, "MorsePlayer", return_value=player):
                with mock.patch.object(self.module, "play_morse_sequence"):
                    app._play_morse_in_thread(".-")

        encoder.assert_not_called()
        player.close.assert_called_once_with()
        self.assertEqual(app._playback_results.get_nowait(), (True, None))

    def test_close_error_is_reported_when_playback_succeeded(self):
        app = self.make_app()
        player = mock.Mock()
        player.close.side_effect = RuntimeError("stream close failed")
        with mock.patch.object(self.module, "morse", return_value=".-"):
            with mock.patch.object(self.module, "MorsePlayer", return_value=player):
                with mock.patch.object(self.module, "play_morse_sequence"):
                    app._play_morse_in_thread("A")

        succeeded, error_message = app._playback_results.get_nowait()
        self.assertFalse(succeeded)
        self.assertIn("RuntimeError: stream close failed", error_message)

    def test_close_error_does_not_replace_primary_playback_error(self):
        app = self.make_app()
        player = mock.Mock()
        player.close.side_effect = RuntimeError("stream close failed")
        with mock.patch.object(self.module, "morse", return_value=".-"):
            with mock.patch.object(self.module, "MorsePlayer", return_value=player):
                with mock.patch.object(
                    self.module, "play_morse_sequence",
                    side_effect=RuntimeError("stream write failed"),
                ):
                    app._play_morse_in_thread("A")

        succeeded, error_message = app._playback_results.get_nowait()
        self.assertFalse(succeeded)
        self.assertIn("RuntimeError: stream write failed", error_message)


class FakeAudioPlayer:
    def __init__(self):
        self.events = []

    def play_sine(self, duration_ms):
        self.events.append(("tone", duration_ms))

    def play_silence(self, duration_ms):
        self.events.append(("silence", duration_ms))


class MorsePlaybackTimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_tk_module()

    def assert_playback(self, sequence, expected):
        player = FakeAudioPlayer()
        self.module.play_morse_sequence(sequence, player)
        self.assertEqual(player.events, expected)

    def test_dot_has_no_trailing_silence(self):
        self.assert_playback(".", [("tone", 60)])

    def test_dah_is_three_units(self):
        self.assert_playback("-", [("tone", 180)])

    def test_letter_separator_is_three_units(self):
        self.assert_playback(
            ".\001-",
            [("tone", 60), ("silence", 180), ("tone", 180)],
        )

    def test_word_separator_is_seven_units(self):
        self.assert_playback(
            ". -",
            [("tone", 60), ("silence", 420), ("tone", 180)],
        )
