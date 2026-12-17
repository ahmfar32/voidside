"""Dark theme palette, ttk styles and small widgets for SubCraft."""
import tkinter as tk
from tkinter import ttk

BG = "#141419"
SIDEBAR = "#101014"
PANEL = "#1b1b22"
CARD = "#24242e"
CARD_HOVER = "#2f2f3b"
BORDER = "#2f2f3b"
TEXT = "#f1f1f4"
MUTED = "#9b9ba6"
ACCENT = "#8b5cf6"
ACCENT_HOVER = "#a07dff"
GREEN = "#4ade80"
FONT = "Segoe UI"
MONO = "Consolas"


def setup(root):
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=TEXT, font=(FONT, 10), borderwidth=0)
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=CARD)
    style.configure("Panel.TFrame", background=PANEL)
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Card.TLabel", background=CARD, foreground=TEXT)
    style.configure("CardMuted.TLabel", background=CARD, foreground=MUTED)
    style.configure("Muted.TLabel", background=BG, foreground=MUTED)
    style.configure("Title.TLabel", font=(FONT, 24, "bold"))
    style.configure("Section.TLabel", background=BG, font=(FONT, 12, "bold"))
    style.configure("Dark.TEntry", fieldbackground=CARD, foreground=TEXT,
                    insertcolor=TEXT, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER)
    style.configure("Dark.TSpinbox", fieldbackground=CARD, foreground=TEXT,
                    arrowcolor=MUTED, bordercolor=BORDER, insertcolor=TEXT)
    style.configure("Dark.TCheckbutton", background=BG, foreground=TEXT,
                    indicatorbackground=CARD, indicatorforeground=ACCENT)
    style.map("Dark.TCheckbutton", background=[("active", BG)],
              indicatorbackground=[("selected", ACCENT)], indicatorforeground=[("selected", "white")])
    style.configure("Accent.Horizontal.TProgressbar", troughcolor=CARD, background=ACCENT,
                    bordercolor=BG, lightcolor=ACCENT, darkcolor=ACCENT, thickness=6)
    style.configure("Vertical.TScrollbar", background=CARD, troughcolor=BG,
                    bordercolor=BG, arrowcolor=MUTED, darkcolor=CARD, lightcolor=CARD)


class FlatButton(tk.Label):
    """Hover-capable flat button built on a Label."""

    def __init__(self, master, text, command=None, accent=False, padx=14, pady=8,
                 size=10, bold=False, anchor="center", **kw):
        self._accent = accent
        self._command = command
        self._enabled = True
        bg = ACCENT if accent else CARD
        fg = "white" if accent else TEXT
        super().__init__(master, text=text, bg=bg, fg=fg,
                         font=(FONT, size, "bold" if bold else "normal"),
                         padx=padx, pady=pady, cursor="hand2", anchor=anchor, **kw)
        self.bind("<Button-1>", self._click)
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))

    def _hover(self, inside):
        if not self._enabled:
            return
        self.configure(bg=(ACCENT_HOVER if inside else ACCENT) if self._accent
                       else (CARD_HOVER if inside else CARD))

    def _click(self, _event):
        if self._enabled and self._command:
            self._command()

    def set_enabled(self, enabled):
        self._enabled = enabled
        if enabled:
            self.configure(bg=ACCENT if self._accent else CARD,
                           fg="white" if self._accent else TEXT, cursor="hand2")
        else:
            self.configure(bg=CARD, fg=MUTED, cursor="arrow")


def card(master, **kw):
    return tk.Frame(master, bg=CARD, highlightbackground=BORDER,
                    highlightthickness=1, **kw)


def section_label(master, text, bg=BG):
    return tk.Label(master, text=text, bg=bg, fg=MUTED, font=(FONT, 9, "bold"))


BLOCK_PALETTES = {
    "grass": ("#6abe45", "#8fd65e", "#4f9a30", "#7a5230", "#8f6238"),
    "stone": ("#8a8a90", "#a5a5ab", "#6d6d73", "#7c7c82", "#97979d"),
    "diamond": ("#4fd1c5", "#7de8dd", "#2fa89e", "#3b8f86", "#5cc9bd"),
    "gold": ("#e0b53a", "#f2cf62", "#b8912a", "#c9a233", "#d9b84a"),
    "dirt": ("#8a5f3c", "#a1724a", "#6e4a2c", "#7d5535", "#96693f"),
}


def draw_block(canvas, x, y, size, kind="grass", seed=0):
    """Draw a tiny pixel-art block on a canvas."""
    palette = BLOCK_PALETTES.get(kind, BLOCK_PALETTES["stone"])
    n = 6
    cell = size / n
    for i in range(n):
        for j in range(n):
            h = (i * 7 + j * 13 + seed) % len(palette)
            color = palette[h] if (i * 3 + j * 5 + seed) % 4 else palette[0]
            canvas.create_rectangle(x + i * cell, y + j * cell,
                                    x + (i + 1) * cell, y + (j + 1) * cell,
                                    fill=color, outline="")
