"""Friendly crash explanation dialog."""
import customtkinter as ctk

import theme

ICONS = {"ram": "memory", "java": "tune", "mods": "mods", "gpu": "settings",
         "other": "close"}


def show(app, diagnosis):
    win = ctk.CTkToplevel(app)
    win.title("Crash report")
    win.geometry(f"470x330+{app.winfo_rootx() + 150}+{app.winfo_rooty() + 120}")
    win.configure(fg_color=theme.BG)
    win.transient(app)
    win.grab_set()

    ctk.CTkLabel(win, text=theme.icon(ICONS.get(diagnosis["kind"], "close")),
                 font=ctk.CTkFont(theme.ICON_FONT, 38),
                 text_color=theme.RED).pack(pady=(26, 4))
    ctk.CTkLabel(win, text=diagnosis["title"], font=app.fonts["h1"],
                 text_color=theme.TEXT, wraplength=410).pack(padx=24)
    ctk.CTkLabel(win, text=diagnosis["advice"], font=app.fonts["body"],
                 text_color=theme.MUTED, wraplength=410, justify="center"
                 ).pack(padx=24, pady=(8, 14))
    report = diagnosis.get("report")
    if report:
        ctk.CTkLabel(win, text=f"Source: {report.name}", font=app.fonts["tiny"],
                     text_color=theme.MUTED).pack(pady=(0, 10))

    row = ctk.CTkFrame(win, fg_color="transparent")
    row.pack(pady=(0, 22))
    ctk.CTkButton(row, text="Open console", width=110, height=32, corner_radius=8,
                  font=app.fonts["small"], fg_color=theme.SURFACE_2,
                  hover_color=theme.BORDER, text_color=theme.TEXT,
                  command=app.open_console).pack(side="left", padx=4)
    ctk.CTkButton(row, text="Open logs", width=100, height=32, corner_radius=8,
                  font=app.fonts["small"], fg_color=theme.SURFACE_2,
                  hover_color=theme.BORDER, text_color=theme.TEXT,
                  command=app.open_logs_folder).pack(side="left", padx=4)
    ctk.CTkButton(row, text="OK", width=80, height=32, corner_radius=8,
                  font=app.fonts["small"], fg_color=theme.RED,
                  hover_color=theme.RED_HOVER, command=win.destroy
                  ).pack(side="left", padx=4)
