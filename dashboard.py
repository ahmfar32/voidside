"""Dashboard: SKLauncher-inspired clean layout — fast, centered, minimal."""
import tkinter as tk

import customtkinter as ctk

import hub
import theme


def build(app, page):
    page.grid_columnconfigure(0, weight=1)
    page.grid_rowconfigure(0, weight=1)

    main = ctk.CTkFrame(page, fg_color="transparent")
    main.grid(row=0, column=0, sticky="nsew")
    main.grid_columnconfigure(0, weight=1)
    main.grid_rowconfigure(1, weight=1)   # center area expands

    background(app, main)
    _center_panel(app, main)


# ---------------------------------------------------------------- background
def background(app, parent):
    canvas = tk.Canvas(parent, bg=theme.BG, highlightthickness=0)
    canvas.place(x=0, y=0, relwidth=1, relheight=1)
    state = {"phase": 0.0, "ready": False}

    def redraw(_event=None):
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 10 or height < 10:
            return
        image = theme.render_hero_image(width, height, state["phase"])
        photo = _to_photo(image)
        canvas.delete("all")
        canvas.create_image(0, 0, anchor="nw", image=photo)
        canvas._hero_photo = photo
        _tint_cards(app, state["phase"])

    def _to_photo(image):
        import io
        from PIL import ImageTk
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        return ImageTk.PhotoImage(data=buf.getvalue())

    def tick():
        state["phase"] += 0.65
        if app.current_page == "dashboard":
            redraw()
        app.after(600, tick)

    canvas.bind("<Configure>", redraw)
    app.after(300, tick)   # slight delay so window renders first


def _tint_cards(app, phase):
    page = app.pages.get("dashboard")
    if page is None:
        return
    h = page.winfo_height()
    if h < 60:
        return
    _walk_tint(page, page.winfo_rooty(), h, phase)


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
                child.configure(fg_color=theme.blend(shade, theme.GLASS, 0.25))
            except Exception:
                pass
        _walk_tint(child, top, height, phase)


def _is_glass(color):
    if isinstance(color, (list, tuple)):
        return all(v == theme.GLASS for v in color)
    return color == theme.GLASS


# ---------------------------------------------------------------- center panel (SKLauncher style)
def _center_panel(app, parent):
    """Central column: account bar + big play + version + recent instances."""
    outer = ctk.CTkFrame(parent, fg_color="transparent")
    outer.grid(row=0, column=0, rowspan=2, sticky="nsew")
    outer.grid_columnconfigure(0, weight=1)
    outer.grid_rowconfigure(0, weight=1)

    # vertically centered inner frame
    inner = ctk.CTkFrame(outer, fg_color="transparent")
    inner.grid(row=0, column=0, sticky="")
    inner.grid_columnconfigure(0, weight=1)

    # ---- account strip
    acct = ctk.CTkFrame(inner, fg_color=theme.SURFACE_2, corner_radius=14,
                        border_width=1, border_color=theme.BORDER)
    acct.grid(row=0, column=0, sticky="ew", pady=(0, 18), ipady=6, ipadx=12)
    ctk.CTkLabel(acct, text="\u25cf", text_color=theme.CYAN,
                 font=app.fonts["body"]).pack(side="left", padx=(14, 6))
    ctk.CTkLabel(acct, textvariable=app.account_var, font=app.fonts["h2"],
                 text_color=theme.TEXT).pack(side="left")
    ctk.CTkLabel(acct, textvariable=app.account_type_var, font=app.fonts["small"],
                 text_color=theme.MUTED).pack(side="left", padx=(8, 0))
    ctk.CTkButton(acct, text="Switch", width=72, height=28, corner_radius=8,
                  font=app.fonts["small"], fg_color=theme.CYAN_DIM,
                  hover_color=theme.CYAN, text_color=theme.CYAN,
                  command=app.open_login).pack(side="right", padx=14)

    # ---- big PLAY button  (SKLauncher center-piece)
    play_wrap = ctk.CTkFrame(inner, fg_color="transparent")
    play_wrap.grid(row=1, column=0, pady=(0, 16))
    glow = ctk.CTkFrame(play_wrap, fg_color=theme.RED_GLOW, corner_radius=36)
    glow.pack()
    app.play_btn = ctk.CTkButton(
        glow, text="\u25b6  PLAY", command=app.on_play,
        font=ctk.CTkFont(theme.FONT, 32, "bold"),
        fg_color=theme.RED, hover_color=theme.RED_HOVER,
        text_color="white", corner_radius=32, height=72, width=320)
    app.play_btn.pack(padx=5, pady=5)

    pulse = {"s": 0, "h": False}
    shades = (theme.RED_GLOW, theme.blend(theme.RED_GLOW, theme.RED, 0.5))

    def _enter(_e=None): pulse["h"] = True;  glow.configure(fg_color=theme.RED_HOVER)
    def _leave(_e=None): pulse["h"] = False; glow.configure(fg_color=theme.RED_GLOW)
    for w in (app.play_btn, glow):
        w.bind("<Enter>", _enter); w.bind("<Leave>", _leave)

    def _breathe():
        if app.current_page == "dashboard" and not pulse["h"]:
            pulse["s"] = (pulse["s"]+1) % 2
            glow.configure(fg_color=shades[pulse["s"]])
        app.after(1200, _breathe)
    app.after(1200, _breathe)

    # ---- version row
    ver = ctk.CTkFrame(inner, fg_color="transparent")
    ver.grid(row=2, column=0, sticky="ew", pady=(0, 18))
    ver.grid_columnconfigure(0, weight=1)
    ctk.CTkLabel(ver, text="VERSION", font=app.fonts["tiny"],
                 text_color=theme.MUTED).grid(row=0, column=0, sticky="w")
    app.version_menu = ctk.CTkOptionMenu(
        ver, values=["Loading\u2026"], variable=app.version_var,
        font=app.fonts["body"], height=38,
        fg_color=theme.SURFACE_2, button_color=theme.CYAN_DIM,
        button_hover_color=theme.CYAN, dropdown_fg_color=theme.SURFACE,
        dropdown_hover_color=theme.CYAN_DIM, dropdown_text_color=theme.TEXT,
        text_color=theme.TEXT)
    app.version_menu.grid(row=1, column=0, sticky="ew", pady=(4, 0))
    ctk.CTkLabel(ver, textvariable=app.play_status_var, font=app.fonts["tiny"],
                 text_color=theme.MUTED).grid(row=2, column=0, sticky="w", pady=(4, 0))

    # progress bar
    app.progress_bar = ctk.CTkProgressBar(inner, height=4, corner_radius=2,
                                          progress_color=theme.CYAN,
                                          fg_color=theme.SURFACE_2)
    app.progress_bar.grid(row=3, column=0, sticky="ew", pady=(0, 18))
    app.progress_bar.set(0)

    # ---- nav shortcuts (4 buttons)
    nav = ctk.CTkFrame(inner, fg_color="transparent")
    nav.grid(row=4, column=0, sticky="ew", pady=(0, 18))
    for c in range(4):
        nav.grid_columnconfigure(c, weight=1)
    items = [
        ("Versions", "games",   theme.CYAN,  theme.CYAN_DIM,  "versions"),
        ("Mods",     "mods",    theme.AMBER, theme.AMBER_DIM, "mods"),
        ("Skins",    "skins",   theme.BLUE,  theme.BLUE_DIM,  "skins"),
        ("Servers",  "servers", theme.RED,   theme.RED_DIM,   "servers"),
    ]
    for col, (label, icon_name, color, dim, pg) in enumerate(items):
        padx = (0 if col == 0 else 5, 0 if col == 3 else 5)
        ctk.CTkButton(
            nav, text=f"  {label}",
            image=theme.icon_image(icon_name, (18, 18), color),
            compound="left", anchor="center",
            height=42, corner_radius=12,
            font=app.fonts["small"],
            fg_color=dim, hover_color=theme.blend(dim, color, 0.4),
            text_color=color, border_width=1, border_color=color,
            command=lambda p=pg: app.show_page(p)).grid(
                row=0, column=col, sticky="ew", padx=padx)

    # ---- console button (small, below nav)
    ctk.CTkButton(inner, text="Open Console", height=28, corner_radius=8,
                  font=app.fonts["tiny"], fg_color="transparent",
                  hover_color=theme.SURFACE_2, text_color=theme.MUTED,
                  command=app.open_console).grid(row=5, column=0, pady=(0, 12))

    # ---- recent instances  (mini list, SKLauncher style)
    inst_card = theme.card(inner, corner_radius=14)
    inst_card.grid(row=6, column=0, sticky="ew", pady=(0, 8))
    inst_card.grid_columnconfigure(0, weight=1)
    ctk.CTkLabel(inst_card, text="Recent", font=app.fonts["h2"],
                 text_color=theme.TEXT, anchor="w").grid(
                     row=0, column=0, sticky="w", padx=14, pady=(10, 4))
    listing = ctk.CTkFrame(inst_card, fg_color="transparent")
    listing.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
    listing.grid_columnconfigure(0, weight=1)

    def refresh():
        for child in listing.winfo_children():
            child.destroy()
        opts = app.version_options()[:4]
        if opts == ["Loading\u2026"]:
            ctk.CTkLabel(listing, text="Loading\u2026", font=app.fonts["small"],
                         text_color=theme.MUTED).pack(pady=8)
            return
        for rank, vid in enumerate(opts, 1):
            row = ctk.CTkFrame(listing, fg_color=theme.SURFACE_2, corner_radius=8,
                               height=38)
            row.pack(fill="x", pady=2)
            row.pack_propagate(False)
            fabric = "fabric" in vid.lower()
            clr = theme.CYAN if fabric else theme.MUTED
            ctk.CTkLabel(row, text=vid[:34], font=app.fonts["small"],
                         text_color=theme.TEXT, anchor="w").pack(
                             side="left", padx=(12, 4))
            ctk.CTkLabel(row, text="Fabric" if fabric else "Vanilla",
                         font=app.fonts["tiny"], text_color=clr).pack(side="right", padx=8)
            ctk.CTkButton(row, text="\u25b6", width=32, height=28, corner_radius=6,
                          font=app.fonts["small"], fg_color=theme.RED_DIM,
                          hover_color=theme.RED, text_color=theme.RED_HOVER,
                          command=lambda v=vid: app.play_version(v)).pack(
                              side="right", padx=(0, 4))
            for child in (row,) + tuple(row.winfo_children()):
                child.bind("<Button-1>", lambda _e, v=vid: app.version_var.set(v))

    app.refresh_instances = refresh
    refresh()
    app.progress_var = app.progress_var   # keep ref

