"""Selectable, copyable dialogs for application error messages."""

import tkinter as tk
from tkinter import ttk


def show_copyable_error(parent, title, message):
    """Show an error dialog whose complete message can be selected or copied."""
    value = str(message)
    dialog = tk.Toplevel(parent)
    dialog.title(title)
    dialog.transient(parent)
    dialog.geometry("760x380")
    dialog.minsize(480, 220)

    container = ttk.Frame(dialog, padding=10)
    container.pack(fill=tk.BOTH, expand=True)

    text_frame = ttk.Frame(container)
    text_frame.pack(fill=tk.BOTH, expand=True)

    message_area = tk.Text(
        text_frame, wrap=tk.WORD, height=12, width=88,
        padx=6, pady=6, undo=False, exportselection=False,
    )
    scrollbar = ttk.Scrollbar(
        text_frame, orient=tk.VERTICAL, command=message_area.yview
    )
    message_area.configure(yscrollcommand=scrollbar.set)
    message_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    message_area.insert("1.0", value)
    message_area.configure(state=tk.DISABLED)

    button_frame = ttk.Frame(container)
    button_frame.pack(fill=tk.X, pady=(8, 0))

    def copy_message():
        dialog.clipboard_clear()
        dialog.clipboard_append(value)
        dialog.update_idletasks()

    ttk.Button(
        button_frame, text="エラーメッセージをコピー",
        command=copy_message,
    ).pack(side=tk.LEFT)
    ttk.Button(
        button_frame, text="閉じる", command=dialog.destroy,
    ).pack(side=tk.RIGHT)

    def select_all(event):
        message_area.tag_add("sel", "1.0", "end-1c")
        return "break"

    message_area.bind("<Control-a>", select_all)
    message_area.bind("<Control-A>", select_all)
    message_area.bind("<Control-c>", lambda event: (copy_message(), "break")[1])
    message_area.bind("<Control-C>", lambda event: (copy_message(), "break")[1])
    dialog.bind("<Escape>", lambda event: dialog.destroy())
    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    dialog.grab_set()
    message_area.focus_set()
    dialog.wait_window()
