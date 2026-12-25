"""Content hub: instances and playtime for the new dashboard layout."""
import datetime
import tkinter as tk

import customtkinter as ctk

import theme


def bottom(app, parent):
    row = ctk.CTkFrame(parent, fg_color="transparent")
    row.grid(row=3, column=0, sticky="nsew", pady=(0, 14))
    row.grid_columnconfigure(0, weight=3)
    row.grid_columnconfigure(1, weight=2)
    row.grid_rowconfigure(0, weight=1)
    instances(app, row)
    playtime(app, row)


def instances(app, parent):
    card = theme.card(parent, corner_radius=16)
    card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
    card.grid_columnconfigure(0, weight=1)

    head = ctk.CTkFrame(card, fg_color="transparent")
    head.pack(fill="x", padx=16, pady=(14, 6))
    ctk.CTkLabel(head, text="Recent Instances", font=app.fonts["h2"],
                 text_color=theme.TEXT, anchor="w").pack(side="left")
    ctk.CTkButton(head, text="Browse All", width=80, height=26, corner_radius=8,
                  font=app.fonts["tiny"], fg_color=theme.SURFACE_2,
                  hover_color=theme.CYAN_DIM, text_color=theme.MUTED,
                  command=lambda: app.show_page("versions")).pack(side="right")

    listing = ctk.CTkFrame(card, fg_color="transparent")
    listing.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    def refresh():
        for child in listing.winfo_children():
            child.destroy()
        options = app.version_options()[:5]
        if options == ["Loading\u2026"]:
            ctk.CTkLabel(listing, text="Loading\u2026", font=app.fonts["small"],
                         text_color=theme.MUTED).pack(pady=14)
            return
        for rank, vid in enumerate(options, start=1):
            row = ctk.CTkFrame(listing, fg_color=theme.SURFACE_2, corner_radius=10,
                               height=44)
            row.pack(fill="x", pady=3)
            row.pack_propagate(False)

            # rank badge
            ctk.CTkLabel(row, text=f"{rank}", font=app.fonts["tiny"],
                         text_color=theme.MUTED, width=24,
                         fg_color="transparent").pack(side="left", padx=(10, 0))

            icon = tk.Canvas(row, width=28, height=30, bg=theme.SURFACE_2,
                             highlightthickness=0)
            kind = ["grass", "stone", "diamond", "gold", "emerald"][rank % 5]
            theme.draw_cube(icon, 14, 5, 17, kind, seed=rank)
            icon.pack(side="left", padx=(4, 8))

            ctk.CTkLabel(row, text=vid[:30], font=app.fonts["small"],
                         text_color=theme.TEXT, anchor="w").pack(
                             side="left", fill="x", expand=True)

            fabric = "fabric" in vid.lower()
            lbl = "Fabric" if fabric else "Vanilla"
            clr = theme.CYAN if fabric else theme.MUTED
            dim = theme.CYAN_DIM if fabric else theme.SURFACE
            theme.badge(row, lbl, clr, dim, app.fonts["tiny"]).pack(
                side="right", padx=(4, 10))

            for child in (row,) + tuple(row.winfo_children()):
                child.bind("<Button-1>", lambda _e, v=vid: app.version_var.set(v))

    app.refresh_instances = refresh
    refresh()


def playtime(app, parent):
    card = theme.card(parent, corner_radius=16)
    card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

    head = ctk.CTkFrame(card, fg_color="transparent")
    head.pack(fill="x", padx=16, pady=(14, 4))
    total_lbl = ctk.CTkLabel(head, text="0m",
                              font=ctk.CTkFont(theme.FONT, 26, "bold"),
                              text_color=theme.TEXT)
    total_lbl.pack(side="left")
    ctk.CTkLabel(head, text="last 7 days", font=app.fonts["small"],
                 text_color=theme.MUTED).pack(side="left", padx=(10, 0), pady=(8, 0))

    chart = tk.Canvas(card, height=90, bg=theme.GLASS, highlightthickness=0)
    chart.pack(fill="both", expand=True, padx=14, pady=(4, 14))

    def refresh(_event=None):
        today = datetime.date.today()
        days = [today - datetime.timedelta(days=d) for d in range(6, -1, -1)]
        stats = app.cfg.get("playtime", {})
        values = [stats.get(d.isoformat(), 0) for d in days]
        hours, mins = divmod(sum(values) // 60, 60)
        total_lbl.configure(
            text=f"{hours}h {mins}m" if hours else f"{mins}m")
        w, h = chart.winfo_width(), chart.winfo_height()
        if w < 20 or h < 20:
            return
        chart.delete("all")
        peak = max(values) or 1
        slot = w / 7
        bar_w = max(4, slot * 0.52)
        for i, (day, val) in enumerate(zip(days, values)):
            bar_h = max(4, (h - 26) * val / peak)
            x = i * slot + (slot - bar_w) / 2
            is_today = i == 6
            fill = theme.CYAN if is_today else theme.blend(theme.BLUE, theme.CYAN, 0.3)
            # draw rounded bar via rectangle
            chart.create_rectangle(
                x, h - 20 - bar_h, x + bar_w, h - 20,
                fill=fill, outline="", width=0)
            # today highlight dot
            if is_today:
                cx = x + bar_w / 2
                chart.create_oval(cx - 3, h - 24 - bar_h,
                                  cx + 3, h - 18 - bar_h,
                                  fill=theme.CYAN, outline="")
            chart.create_text(x + bar_w / 2, h - 8, text=day.strftime("%a"),
                              fill=theme.MUTED if not is_today else theme.CYAN,
                              font=("Segoe UI", 7))

    app.refresh_playtime = refresh
    chart.bind("<Configure>", refresh)
    refresh()
