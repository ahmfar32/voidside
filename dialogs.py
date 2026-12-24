"""Shared dialogs and small UI utilities: confirm, tooltip, empty state."""
import customtkinter as ctk

import theme


def confirm_dialog(app, title, message, confirm_text="Confirm", danger=False):
    """Modal confirmation dialog. Returns True when confirmed."""
    result = {"ok": False}
    win = ctk.CTkToplevel(app)
    win.title(title)
    win.geometry(f"430x215+{app.winfo_rootx() + 300}+{app.winfo_rooty() + 220}")
    win.configure(fg_color=theme.SURFACE)
    win.transient(app)
    win.grab_set()
    win.resizable(False, False)

    ctk.CTkLabel(win, text=title, font=app.fonts["h1"], text_color=theme.TEXT,
                 anchor="w").pack(fill="x", padx=20, pady=(18, 4))
    ctk.CTkLabel(win, text=message, font=app.fonts["body"], text_color=theme.MUTED,
                 anchor="w", justify="left", wraplength=380).pack(fill="x", padx=20)

    row = ctk.CTkFrame(win, fg_color="transparent")
    row.pack(side="bottom", fill="x", padx=20, pady=16)

    def close(value):
        result["ok"] = value
        win.destroy()

    theme.ghost_button(row, "Cancel", command=lambda: close(False), width=90
                       ).pack(side="right", padx=(8, 0))
    builder = theme.primary_button if danger else theme.secondary_button
    builder(row, confirm_text, command=lambda: close(True), width=130
            ).pack(side="right")
    win.bind("<Escape>", lambda _e: close(False))
    win.bind("<Return>", lambda _e: close(True))
    win.wait_window()
    return result["ok"]


class Tooltip:
    """Hover label shown next to a widget (400 ms delay)."""

    def __init__(self, widget, text, delay=400):
        self.widget = widget
        self.text = text
        self.delay = delay
        self.window = None
        self.job = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        self.job = self.widget.after(self.delay, self._show)

    def _show(self):
        if self.window is not None:
            return
        x = self.widget.winfo_rootx() + self.widget.winfo_width() + 8
        y = self.widget.winfo_rooty() + 4
        window = ctk.CTkToplevel(self.widget)
        window.overrideredirect(True)
        window.attributes("-topmost", True)
        window.configure(fg_color=theme.SURFACE_2)
        box = ctk.CTkFrame(window, fg_color=theme.SURFACE_2, corner_radius=6,
                          border_width=1, border_color=theme.BORDER)
        box.pack()
        ctk.CTkLabel(box, text=self.text, font=ctk.CTkFont(theme.FONT, 11),
                     text_color=theme.TEXT).pack(padx=8, pady=2)
        window.geometry(f"+{x}+{y}")
        self.window = window

    def _hide(self, _event=None):
        self._cancel()
        if self.window is not None:
            self.window.destroy()
            self.window = None

    def _cancel(self):
        if self.job:
            try:
                self.widget.after_cancel(self.job)
            except (ValueError, RuntimeError):
                pass
            self.job = None


def empty_state(master, icon_name, title, hint, action_text=None, action=None):
    """A friendly placeholder with a hint about what to do next."""
    box = ctk.CTkFrame(master, fg_color="transparent")
    if icon_name:
        ctk.CTkLabel(box, text="", image=theme.icon_image(icon_name, (28, 28),
                                                         theme.FAINT),
                     fg_color="transparent").pack(pady=(16, 4))
    ctk.CTkLabel(box, text=title, font=ctk.CTkFont(theme.FONT, 15, "bold"),
                 text_color=theme.TEXT_SOFT).pack(pady=(2, 2))
    ctk.CTkLabel(box, text=hint, font=ctk.CTkFont(theme.FONT, 11),
                 text_color=theme.MUTED, wraplength=340, justify="center").pack()
    if action_text:
        theme.secondary_button(box, action_text, command=action).pack(pady=(10, 16))
    return box
