"""Dashboard: greeting header, quick play, content hub and the play bar."""
import tkinter as tk

import customtkinter as ctk

import hub
import theme


def build(app, page):
    page.grid_columnconfigure(0, weight=1)
    page.grid_columnconfigure(1, minsize=280)
    page.grid_rowconfigure(0, weight=1)

    main = ctk.CTkFrame(page, fg_color="transparent")
    main.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
    main.grid_columnconfigure(0, weight=1)
    main.grid_rowconfigure(0, minsize=92)
    main.grid_rowconfigure(3, weight=1)

    background(app, main)
    quick_play(app, main)
    hub.content_hub(app, main)
    hub.bottom(app, main)
    play_bar(app, main)
    news(app, page)


# ---------------------------------------------------------------- background
def background(app, parent):
    canvas = tk.Canvas(parent, bg=theme.BG, highlightthickness=0)
    canvas.place(x=0, y=0, relwidth=1, relheight=1)
    state = {"phase": 0.0}

    def redraw(_event=None):
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width > 10 and height > 10:
            image = theme.render_hero_image(width, height, state["phase"])
            photo = _to_photo(image)
            canvas.delete("all")
            canvas.create_image(0, 0, anchor="nw", image=photo)
            canvas._hero_photo = photo  # keep a reference
            draw_greeting(canvas, app)

    def _to_photo(image):
        import io
        from PIL import ImageTk
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return ImageTk.PhotoImage(data=buffer.getvalue())

    def tick():
        state["phase"] += 0.45
        if app.current_page == "dashboard":
            redraw()
            _tint_cards(app, state["phase"])
        app.after(900, tick)

    canvas.bind("<Configure>", redraw)
    app.after(900, tick)
    ctk.CTkButton(parent, text=f"{theme.icon('games')}  Browse Library", height=38,
                  corner_radius=12, font=app.fonts["small"], fg_color=theme.SURFACE,
                  hover_color=theme.SURFACE_2, text_color=theme.TEXT,
                  border_width=1, border_color=theme.BORDER,
                  command=lambda: app.show_page("versions")
                  ).place(relx=1.0, y=12, x=-10, anchor="ne")


def draw_greeting(canvas, app):
    canvas.create_text(26, 16, text=f"WELCOME BACK, {app.account_var.get().upper()}",
                       anchor="nw", fill=theme.BLUE, font=("Segoe UI", 9, "bold"))
    canvas.create_text(26, 36, text="Your world, one click away.", anchor="nw",
                       fill=theme.TEXT, font=("Segoe UI", 26, "bold"))


def _tint_cards(app, phase):
    """Tint glass cards with the gradient color behind them (fake transparency)."""
    page = app.pages.get("dashboard")
    if page is None:
        return
    height = page.winfo_height()
    if height < 60:
        return
    _walk_tint(page, page.winfo_rooty(), height, phase)


def _walk_tint(widget, top, height, phase):
    for child in widget.winfo_children():
        try:
            color = child.cget("fg_color")
        except Exception:
            color = None
        if _is_glass(color) or getattr(child, "_voidside_glass", False):
            child._voidside_glass = True
            center = child.winfo_rooty() - top + child.winfo_height() / 2
            shade = theme.hero_shade(center / height, phase)
            try:
                child.configure(fg_color=theme.blend(shade, theme.GLASS, 0.30))
            except Exception:
                pass
        _walk_tint(child, top, height, phase)


def _is_glass(color):
    if isinstance(color, (list, tuple)):
        return all(value == theme.GLASS for value in color)
    return color == theme.GLASS


# ---------------------------------------------------------------- quick play
def quick_play(app, parent):
    card = theme.card(parent)
    card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
    row = ctk.CTkFrame(card, fg_color="transparent")
    row.pack(fill="x", padx=14, pady=8)
    ctk.CTkLabel(row, text=f"{theme.icon('games')}  Quick Play", font=app.fonts["h2"],
                 text_color=theme.MUTED).pack(side="left", padx=(0, 14))
    kinds = ("grass", "stone", "diamond", "gold", "dirt", "redstone", "emerald")
    for index, kind in enumerate(kinds):
        canvas = tk.Canvas(row, width=36, height=38, bg=theme.GLASS,
                           highlightthickness=0, cursor="hand2")
        theme.draw_cube(canvas, 18, 6, 22, kind, seed=index)
        canvas.pack(side="left", padx=3)
        canvas.bind("<Button-1>", lambda _e, i=index: _quick_play(app, i))
    ctk.CTkButton(row, text="Browse Library", height=30, corner_radius=10,
                  font=app.fonts["small"], fg_color=theme.SURFACE_2,
                  hover_color=theme.BORDER, text_color=theme.TEXT,
                  command=lambda: app.show_page("versions")).pack(side="right")


def _quick_play(app, index):
    options = app.version_options()
    if index < len(options):
        app.play_version(options[index])


# ---------------------------------------------------------------- play bar
def play_bar(app, parent):
    bar = theme.card(parent)
    bar.grid(row=4, column=0, sticky="ew")
    bar.grid_columnconfigure(1, weight=1)

    picker = ctk.CTkFrame(bar, fg_color="transparent")
    picker.grid(row=0, column=0, sticky="w", padx=18, pady=14)
    ctk.CTkLabel(picker, text="VERSION", font=app.fonts["tiny"],
                 text_color=theme.MUTED).pack(anchor="w")
    app.version_menu = ctk.CTkOptionMenu(
        picker, values=["Loading versions…"], variable=app.version_var,
        font=app.fonts["body"], width=230, height=34,
        fg_color=theme.SURFACE_2, button_color=theme.SURFACE_2,
        button_hover_color=theme.BORDER, dropdown_fg_color=theme.SURFACE,
        dropdown_hover_color=theme.BLUE_DIM, dropdown_text_color=theme.TEXT,
        text_color=theme.TEXT)
    app.version_menu.pack(pady=(4, 0))

    who = ctk.CTkFrame(bar, fg_color="transparent")
    who.grid(row=0, column=1, sticky="w", padx=16)
    ctk.CTkLabel(who, text="●", text_color=theme.BLUE,
                 font=app.fonts["small"]).pack(side="left")
    ctk.CTkLabel(who, textvariable=app.account_var, font=app.fonts["body"],
                 text_color=theme.TEXT).pack(side="left", padx=(6, 4))
    ctk.CTkLabel(who, textvariable=app.account_type_var, font=app.fonts["tiny"],
                 text_color=theme.MUTED).pack(side="left")
    ctk.CTkLabel(who, textvariable=app.play_status_var, font=app.fonts["small"],
                 text_color=theme.MUTED).pack(side="left", padx=(14, 0))
    ctk.CTkButton(who, text="Console", width=62, height=24, corner_radius=7,
                  font=app.fonts["tiny"], fg_color="transparent",
                  hover_color=theme.SURFACE_2, text_color=theme.MUTED,
                  command=app.open_console).pack(side="left", padx=(10, 0))

    glow = ctk.CTkFrame(bar, fg_color=theme.RED_GLOW, corner_radius=32)
    glow.grid(row=0, column=2, padx=18, pady=12)
    app.play_btn = ctk.CTkButton(
        glow, text="▶  PLAY", command=app.on_play,
        font=app.fonts["h1"], fg_color=theme.RED, hover_color=theme.RED_HOVER,
        text_color="white", corner_radius=28, height=54, width=220)
    app.play_btn.pack(padx=4, pady=4)

    pulse = {"step": 0, "hover": False}
    shades = (theme.RED_GLOW, theme.blend(theme.RED_GLOW, theme.RED, 0.45))

    def enter(_event=None):
        pulse["hover"] = True
        glow.configure(fg_color=theme.RED_HOVER)

    def leave(_event=None):
        pulse["hover"] = False
        glow.configure(fg_color=theme.RED_GLOW)

    for widget in (app.play_btn, glow):
        widget.bind("<Enter>", enter)
        widget.bind("<Leave>", leave)

    def breathe():
        if app.current_page == "dashboard" and not pulse["hover"]:
            pulse["step"] = (pulse["step"] + 1) % len(shades)
            glow.configure(fg_color=shades[pulse["step"]])
        app.after(1500, breathe)

    app.after(1500, breathe)

    app.progress_bar = ctk.CTkProgressBar(bar, height=5, corner_radius=3,
                                         progress_color=theme.RED,
                                         fg_color=theme.SURFACE_2)
    app.progress_bar.grid(row=1, column=0, columnspan=2, sticky="ew",
                          padx=(18, 8), pady=(0, 12))
    app.progress_bar.set(0)
    ctk.CTkLabel(bar, textvariable=app.progress_var, font=app.fonts["tiny"],
                 text_color=theme.MUTED, width=40).grid(row=1, column=2, sticky="w",
                                                        pady=(0, 12), padx=(0, 18))


# ---------------------------------------------------------------- news
def news(app, page):
    panel = ctk.CTkFrame(page, fg_color=theme.GLASS, corner_radius=16,
                        border_width=1, border_color=theme.GLASS_BORDER)
    panel.grid(row=0, column=1, sticky="nsew")
    panel.grid_rowconfigure(1, weight=1)

    head = ctk.CTkFrame(panel, fg_color="transparent")
    head.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 6))
    ctk.CTkLabel(head, text="News", font=app.fonts["h1"],
                 text_color=theme.TEXT).pack(side="left")
    ctk.CTkLabel(head, text="●", font=app.fonts["small"],
                 text_color=theme.RED).pack(side="right")

    feed = ctk.CTkFrame(panel, fg_color="transparent")
    feed.grid(row=1, column=0, sticky="nsew", padx=12)
    items = [
        ("Minecraft 1.21.4 released", "New mobs, blocks and a spooky biome.",
         "DEC 12", theme.RED, "grass"),
        ("Fabric loader 0.16.9", "Performance fixes for the latest version.",
         "DEC 08", theme.BLUE, "diamond"),
        ("Java 21 recommended", "Modern versions need Java 17+. Grab it from settings.",
         "DEC 03", theme.BLUE, "gold"),
    ]
    for title, body, date, color, block in items:
        entry = ctk.CTkFrame(feed, fg_color=theme.SURFACE_2, corner_radius=10)
        entry.pack(fill="x", pady=4)
        row = ctk.CTkFrame(entry, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=8)
        thumb = tk.Canvas(row, width=44, height=44, bg=theme.SURFACE_2,
                         highlightthickness=0)
        thumb.pack(side="left", padx=(0, 10))
        theme.draw_cube(thumb, 22, 8, 22, block, seed=len(title))
        text = ctk.CTkFrame(row, fg_color="transparent")
        text.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(text, text=title, font=app.fonts["h2"], text_color=theme.TEXT,
                     anchor="w", justify="left", wraplength=160).pack(fill="x")
        ctk.CTkLabel(text, text=body, font=app.fonts["tiny"], text_color=theme.MUTED,
                     anchor="w", justify="left", wraplength=160).pack(fill="x")
        ctk.CTkLabel(text, text=date, font=app.fonts["tiny"], text_color=color,
                     anchor="w").pack(fill="x")

    account = ctk.CTkFrame(panel, fg_color=theme.SURFACE_2, corner_radius=12)
    account.grid(row=2, column=0, sticky="ew", padx=12, pady=(12, 6))
    row = ctk.CTkFrame(account, fg_color="transparent")
    row.pack(fill="x", padx=12, pady=10)
    avatar = ctk.CTkLabel(row, text="", image=theme.logo((30, 30)),
                          fg_color="transparent")
    avatar.pack(side="left")
    info = ctk.CTkFrame(row, fg_color="transparent")
    info.pack(side="left", padx=8, fill="x", expand=True)
    ctk.CTkLabel(info, textvariable=app.account_var, font=app.fonts["h2"],
                 text_color=theme.TEXT, anchor="w").pack(fill="x")
    ctk.CTkLabel(info, textvariable=app.account_type_var, font=app.fonts["tiny"],
                 text_color=theme.MUTED, anchor="w").pack(fill="x")
    ctk.CTkButton(row, text="Switch", width=58, height=26, corner_radius=8,
                  font=app.fonts["small"], fg_color=theme.BLUE_DIM,
                  hover_color=theme.BLUE, text_color=theme.BLUE_HOVER,
                  command=app.open_login).pack(side="right")

    community = ctk.CTkFrame(panel, fg_color="transparent")
    community.grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 12))
    ctk.CTkButton(community, text="Discord", height=30, corner_radius=8, font=app.fonts["small"], fg_color=theme.BLUE_DIM,
                  hover_color=theme.BLUE, text_color=theme.BLUE_HOVER,
                  command=app.open_discord).pack(side="left", fill="x", expand=True,
                                                padx=(0, 4))
    ctk.CTkButton(community, text="YouTube", height=30, corner_radius=8, font=app.fonts["small"], fg_color=theme.RED_DIM,
                  hover_color=theme.RED, text_color=theme.RED_HOVER,
                  command=app.open_youtube).pack(side="left", fill="x", expand=True,
                                                padx=(4, 0))
