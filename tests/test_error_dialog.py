"""Tests for selectable and copyable exception dialogs."""

import unittest
from contextlib import ExitStack
from unittest import mock

import morse_error_dialog


class FakeWidget:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.calls = []
        self.bindings = {}
        self.command = None

    def pack(self, **kwargs):
        self.calls.append(("pack", kwargs))

    def configure(self, **kwargs):
        self.calls.append(("configure", kwargs))

    config = configure

    def insert(self, index, value):
        self.calls.append(("insert", index, value))

    def bind(self, sequence, callback):
        self.bindings[sequence] = callback

    def focus_set(self):
        self.calls.append(("focus_set",))

    def yview(self, *args):
        self.calls.append(("yview", args))

    def set(self, *args):
        self.calls.append(("set", args))


class FakeDialog(FakeWidget):
    def __init__(self):
        super().__init__()
        self.clipboard = ""
        self.destroyed = False
        self.protocols = {}

    def title(self, value):
        self.window_title = value

    def transient(self, parent):
        self.parent = parent

    def geometry(self, value):
        self.window_geometry = value

    def minsize(self, width, height):
        self.minimum_size = (width, height)

    def protocol(self, name, callback):
        self.protocols[name] = callback

    def grab_set(self):
        self.grabbed = True

    def wait_window(self):
        pass

    def clipboard_clear(self):
        self.clipboard = ""

    def clipboard_append(self, value):
        self.clipboard += value

    def update_idletasks(self):
        pass

    def destroy(self):
        self.destroyed = True


class CopyableErrorDialogTests(unittest.TestCase):
    def test_complete_message_can_be_copied_without_truncation(self):
        message = "RuntimeError: device unavailable\\nTraceback line 2"
        dialog = FakeDialog()
        text_widgets = []
        buttons = []

        def make_text(*args, **kwargs):
            widget = FakeWidget(**kwargs)
            text_widgets.append(widget)
            return widget

        def make_button(*args, **kwargs):
            widget = FakeWidget(**kwargs)
            widget.command = kwargs.get("command")
            buttons.append(widget)
            return widget

        with ExitStack() as stack:
            stack.enter_context(
                mock.patch.object(
                    morse_error_dialog.tk, "Toplevel", return_value=dialog
                )
            )
            stack.enter_context(
                mock.patch.object(
                    morse_error_dialog.ttk, "Frame",
                    side_effect=lambda *a, **k: FakeWidget(**k),
                )
            )
            stack.enter_context(
                mock.patch.object(
                    morse_error_dialog.tk, "Text", side_effect=make_text
                )
            )
            stack.enter_context(
                mock.patch.object(
                    morse_error_dialog.ttk, "Scrollbar",
                    side_effect=lambda *a, **k: FakeWidget(**k),
                )
            )
            stack.enter_context(
                mock.patch.object(
                    morse_error_dialog.ttk, "Button", side_effect=make_button
                )
            )
            morse_error_dialog.show_copyable_error(None, "Test error", message)

        self.assertEqual(dialog.window_title, "Test error")
        self.assertIn(("pack", mock.ANY), text_widgets[0].calls)
        self.assertTrue(
            any(
                call[0] == "configure" and "yscrollcommand" in call[1]
                for call in text_widgets[0].calls
            )
        )
        self.assertIn(("insert", "1.0", message), text_widgets[0].calls)
        self.assertIn(
            ("configure", {"state": morse_error_dialog.tk.DISABLED}),
            text_widgets[0].calls,
        )
        buttons[0].command()
        self.assertEqual(dialog.clipboard, message)
        buttons[1].command()
        self.assertTrue(dialog.destroyed)


if __name__ == "__main__":
    unittest.main()
