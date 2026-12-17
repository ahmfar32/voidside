"""Content hub, instances and playtime widgets for the dashboard."""
import datetime
import tkinter as tk

import customtkinter as ctk

import theme


def content_hub(app, parent):
    wrap = ctk.CTkFrame(parent, fg_color="transparent")
    wrap.grid(row=2, column=0, sticky="ew", pady=(0, 12))
    ctk.CTkLabel(wrap, text="Explore", font=app.fonts["h2"], text_color=theme.TEXT,
                 anchor="w").pack(fill="x", pady=(0, 6))
    grid = ctk.CTkFrame(wrap, fg_color="transparent")
    grid.pack(fill="x")
    for column in range(3):
        grid.grid_columnconfigure(column, weight=1)
    cards = (
        ("Versions", "Every Mojang release plus mod loaders.", "versions",
         theme.BLUE, theme.BLUE_DIM, "stone"),
        ("Mods & Packs", "Mods, resource packs and shaders from Modrinth.", "mods",
         theme.RED, theme.RED_DIM, "diamond"),
        ("Skins", "Preview your skin or look up any player.", "skins",
         theme.BLUE, theme.BLUE_DIM, "gold"),
    )
    for column, (title, body, target, color, dim, block) in enumerate(cards):
        _hub_card(app, grid, column, title, body, target, color, dim, block)


def _hub_card(app, parent, column, title, body, target, color, dim, block):
    card = theme.card(parent, corner_radius=14)
    padx = (0 if column == 0 else 6, 0 if column == 2 else 6)
    card.grid(row=0, column=column, sticky="nsew", padx=padx)

    art = tk.Canvas(card, height=80, bg=theme.GLASS, highlightthickness=0)
    art.pack(fill="x", padx=1, pady=(1, 0))

    def paint(_event=None):
        width = art.winfo_width()
        if width < 10:
            return
        art.delete("all")
        theme.paint_stops(art, width, 80,
                          [(0.0, theme.SURFACE), (0.55, dim),
                           (1.0, theme.blend(dim, color, 0.45))], bands=60)
        theme.draw_cube(art, width - 42, 24, 34, block, seed=len(title))
        art.create_rectangle(14, 20, 50, 56, fill=theme.SURFACE_2, outline="")
        art.create_text(32, 38, text=title[0], fill=color,
                        font=("Segoe UI", 16, "bold"))

    art.bind("<Configure>", paint)

    text = ctk.CTkFrame(card, fg_color="transparent")
    text.pack(fill="x", padx=12, pady=(8, 10))
    ctk.CTkLabel(text, text=title, font=app.fonts["h2"], text_color=theme.TEXT,
                 anchor="w").pack(fill="x")
    ctk.CTkLabel(text, text=body, font=app.fonts["tiny"], text_color=theme.MUTED,
                 anchor="w", justify="left", wraplength=200).pack(fill="x")
    ctk.CTkButton(text, text="Open", width=60, height=24, corner_radius=8,
                  font=app.fonts["tiny"], fg_color=theme.SURFACE_2,
                  hover_color=color, text_color=theme.TEXT,
                  command=lambda: app.show_page(target)).pack(anchor="w", pady=(8, 0))


def bottom(app, parent):
    row = ctk.CTkFrame(parent, fg_color="transparent")
    row.grid(row=3, column=0, sticky="nsew", pady=(0, 12))
    row.grid_columnconfigure(0, weight=1)
    row.grid_columnconfigure(1, weight=1)
    row.grid_rowconfigure(0, weight=1)
    instances(app, row)
    playtime(app, row)


def instances(app, parent):
    card = theme.card(parent)
    card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
    ctk.CTkLabel(card, text="Your Instances", font=app.fonts["h2"],
                 text_color=theme.TEXT, anchor="w").pack(fill="x", padx=14, pady=(12, 4))
    listing = ctk.CTkFrame(card, fg_color="transparent")
    listing.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def refresh():
        for child in listing.winfo_children():
            child.destroy()
        options = app.version_options()[:4]
        if options == ["Loading…"]:
            ctk.CTkLabel(listing, text="Loading…", font=app.fonts["small"],
                         text_color=theme.MUTED).pack(pady=12)
            return
        for rank, vid in enumerate(options, start=1):
            row = ctk.CTkFrame(listing, fg_color=theme.SURFACE_2, corner_radius=10)
            row.pack(fill="x", pady=2)
            icon = tk.Canvas(row, width=26, height=28, bg=theme.SURFACE_2,
                             highlightthickness=0)
            theme.draw_cube(icon, 13, 4, 16, "grass" if rank % 2 else "stone", seed=rank)
            icon.pack(side="left", padx=(8, 6))
            ctk.CTkLabel(row, text=vid[:26], font=app.fonts["small"],
                         text_color=theme.TEXT, anchor="w").pack(side="left", fill="x",
                                                                expand=True)
            fabric = "fabric" in vid.lower()
            theme.badge(row, "Fabric" if fabric else "Vanilla",
                        theme.BLUE if fabric else theme.MUTED,
                        theme.BLUE_DIM if fabric else theme.SURFACE,
                        app.fonts["tiny"]).pack(side="left")
            ctk.CTkLabel(row, text=f"#{rank}", font=app.fonts["tiny"],
                         text_color=theme.MUTED).pack(side="right", padx=8)
            row.bind("<Button-1>", lambda _e, v=vid: app.version_var.set(v))
            for child in row.winfo_children():
                child.bind("<Button-1>", lambda _e, v=vid: app.version_var.set(v))

    app.refresh_instances = refresh
    refresh()


def playtime(app, parent):
    card = theme.card(parent)
    card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
    head = ctk.CTkFrame(card, fg_color="transparent")
    head.pack(fill="x", padx=14, pady=(12, 0))
    total = ctk.CTkLabel(head, text="0m", font=ctk.CTkFont(theme.FONT, 24, "bold"),
                        text_color=theme.TEXT)
    total.pack(side="left")
    ctk.CTkLabel(head, text="Last 7 days", font=app.fonts["small"],
                 text_color=theme.MUTED).pack(side="left", padx=10, pady=(10, 0))
    chart = tk.Canvas(card, height=80, bg=theme.GLASS, highlightthickness=0)
    chart.pack(fill="both", expand=True, padx=14, pady=(4, 12))

    def refresh(_event=None):
        today = datetime.date.today()
        days = [today - datetime.timedelta(days=offset) for offset in range(6, -1, -1)]
        stats = app.cfg.get("playtime", {})
        values = [stats.get(day.isoformat(), 0) for day in days]
        hours, minutes = divmod(sum(values) // 60, 60)
        total.configure(text=f"{hours}h {minutes}m" if hours else f"{minutes}m")
        width, height = chart.winfo_width(), chart.winfo_height()
        if width < 20 or height < 20:
            return
        chart.delete("all")
        peak = max(values) or 1
        slot = width / 7
        for index, (day, value) in enumerate(zip(days, values)):
            bar_h = max(4, (height - 22) * value / peak)
            x = index * slot + slot * 0.22
            chart.create_rectangle(x, height - 16 - bar_h, x + slot * 0.56,
                                   height - 16,
                                   fill=theme.RED if index == 6 else theme.BLUE,
                                   outline="")
            chart.create_text(x + slot * 0.28, height - 6, text=day.strftime("%a"),
                              fill=theme.MUTED, font=("Segoe UI", 7))

    app.refresh_playtime = refresh
    chart.bind("<Configure>", refresh)
    refresh()
