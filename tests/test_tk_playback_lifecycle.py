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

        with mock.patch.object(self.module.messagebox, "showerror") as showerror:
            app._poll_playback_results()

        self.assertEqual(app.text_area.config_calls, [{"state": self.module.tk.NORMAL}])
        self.assertEqual(app.text_area.deleted, [])
        app._enable_buttons.assert_called_once_with()
        showerror.assert_called_once()
        self.assertIn("audio device failed", showerror.call_args[0][1])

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
        return self.value


class FakeContainer(FakeWidget):
    def __init__(self, children=None):
        super().__init__()
        self.children = children or []

    def winfo_children(self):
        return self.children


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

    def test_empty_input_shows_warning_without_starting_thread(self):
        app = self.make_app("   ")
        with mock.patch.object(self.module.messagebox, "showwarning") as warning:
            with mock.patch.object(self.module.threading, "Thread") as thread:
                app.play_morse_message()

        warning.assert_called_once()
        thread.assert_not_called()
        self.assertEqual(app.text_area.config_calls, [])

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
            thread_factory.call_args.kwargs["args"], ("CQ TEST",)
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
            with mock.patch.object(self.module.messagebox, "showerror") as showerror:
                app.play_morse_message()

        self.assertIsNone(app._playback_thread)
        self.assertEqual(
            app.text_area.config_calls[-1],
            {"state": self.module.tk.NORMAL},
        )
        app._enable_buttons.assert_called_once_with()
        showerror.assert_called_once()
        self.assertIn("thread unavailable", showerror.call_args[0][1])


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

    def test_worker_closes_player_and_reports_success(self):
        app = self.make_app()
        player = mock.Mock()
        with mock.patch.object(self.module, "morse", return_value=".-"):
            with mock.patch.object(self.module, "MorsePlayer", return_value=player):
                with mock.patch.object(self.module, "play_morse_sequence") as play:
                    app._play_morse_in_thread("A")

        play.assert_called_once_with(".-", player)
        player.close.assert_called_once_with()
        self.assertEqual(app._playback_results.get_nowait(), (True, None))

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
        self.assertEqual(
            app._playback_results.get_nowait(),
            (False, "stream write failed"),
        )

    def test_worker_reports_player_construction_error(self):
        app = self.make_app()
        with mock.patch.object(self.module, "morse", return_value=".-"):
            with mock.patch.object(
                self.module, "MorsePlayer",
                side_effect=RuntimeError("no output device"),
            ):
                app._play_morse_in_thread("A")

        self.assertEqual(
            app._playback_results.get_nowait(),
            (False, "no output device"),
        )

    def test_worker_reports_encoding_error_without_creating_player(self):
        app = self.make_app()
        with mock.patch.object(
            self.module, "morse",
            side_effect=ValueError("unsupported character"),
        ):
            with mock.patch.object(self.module, "MorsePlayer") as player_factory:
                app._play_morse_in_thread("あ")

        player_factory.assert_not_called()
        self.assertEqual(
            app._playback_results.get_nowait(),
            (False, "unsupported character"),
        )

    def test_close_error_is_reported_when_playback_succeeded(self):
        app = self.make_app()
        player = mock.Mock()
        player.close.side_effect = RuntimeError("stream close failed")
        with mock.patch.object(self.module, "morse", return_value=".-"):
            with mock.patch.object(self.module, "MorsePlayer", return_value=player):
                with mock.patch.object(self.module, "play_morse_sequence"):
                    app._play_morse_in_thread("A")

        self.assertEqual(
            app._playback_results.get_nowait(),
            (False, "stream close failed"),
        )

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

        self.assertEqual(
            app._playback_results.get_nowait(),
            (False, "stream write failed"),
        )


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

    def test_dot_generates_tone_then_element_gap(self):
        player = FakeAudioPlayer()
        self.module.play_morse_sequence(".", player)
        self.assertEqual(
            player.events,
            [("tone", self.module.DOT_DURATION_MS),
             ("silence", self.module.DOT_DURATION_MS)],
        )

    def test_dah_uses_three_dot_tone_duration(self):
        player = FakeAudioPlayer()
        self.module.play_morse_sequence("-", player)
        self.assertEqual(
            player.events,
            [("tone", self.module.DAH_DURATION_MS),
             ("silence", self.module.DOT_DURATION_MS)],
        )

    def test_letter_separator_uses_configured_letter_gap(self):
        player = FakeAudioPlayer()
        self.module.play_morse_sequence(".\001-", player)
        self.assertEqual(
            player.events,
            [
                ("tone", self.module.DOT_DURATION_MS),
                ("silence", self.module.DOT_DURATION_MS),
                ("silence", self.module.DAH_DURATION_MS - self.module.DOT_DURATION_MS),
                ("silence", self.module.DOT_DURATION_MS),
                ("tone", self.module.DAH_DURATION_MS),
                ("silence", self.module.DOT_DURATION_MS),
            ],
        )

    def test_word_separator_uses_configured_word_gap_without_extra_gap(self):
        player = FakeAudioPlayer()
        self.module.play_morse_sequence(". -", player)
        self.assertEqual(
            player.events,
            [
                ("tone", self.module.DOT_DURATION_MS),
                ("silence", self.module.DOT_DURATION_MS),
                ("silence", self.module.DAH_DURATION_MS * 4),
                ("tone", self.module.DAH_DURATION_MS),
                ("silence", self.module.DOT_DURATION_MS),
            ],
        )
