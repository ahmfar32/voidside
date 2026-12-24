"""Versions library and skins pages."""
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image as PilImage

import skins as skinlib
import theme


def _page_title(app, page, title, subtitle, action=None, action_command=None):
    head = ctk.CTkFrame(page, fg_color="transparent")
    head.pack(fill="x", pady=(0, 14))
    text = ctk.CTkFrame(head, fg_color="transparent")
    text.pack(side="left", fill="x", expand=True)
    ctk.CTkLabel(text, text=title, font=app.fonts["hero"], text_color=theme.TEXT,
                 anchor="w").pack(fill="x")
    ctk.CTkLabel(text, text=subtitle, font=app.fonts["body"], text_color=theme.MUTED,
                 anchor="w").pack(fill="x")
    if action:
        theme.primary_button(head, action, command=action_command, height=34
                             ).pack(side="right", padx=(12, 0))


# ---------------------------------------------------------------- versions
def versions(app, page):
    _page_title(app, page, "Versions", "Every Minecraft version from Mojang, ready to launch.",
                "＋ New instance", app.open_instance_dialog)

    toolbar = ctk.CTkFrame(page, fg_color="transparent")
    toolbar.pack(fill="x", pady=(0, 10))
    search = tk.StringVar()
    entry = ctk.CTkEntry(toolbar, textvariable=search, placeholder_text="Search versions…",
                        height=34, font=app.fonts["body"], fg_color=theme.SURFACE_2,
                        border_color=theme.BORDER, text_color=theme.TEXT)
    entry.pack(side="left", fill="x", expand=True)

    current = tk.StringVar(value="All")
    filters = ctk.CTkSegmentedButton(
        toolbar, values=["All", "Release", "Snapshot", "Installed"],
        variable=current, font=app.fonts["small"], height=34, corner_radius=10,
        fg_color=theme.SURFACE, selected_color=theme.BLUE,
        selected_hover_color=theme.BLUE_HOVER, unselected_color=theme.SURFACE,
        unselected_hover_color=theme.SURFACE_2, text_color=theme.TEXT)
    filters.pack(side="left", padx=(10, 0))
    ctk.CTkButton(toolbar, text="↻", width=34, height=34, corner_radius=10,
                  font=app.fonts["body"], fg_color=theme.SURFACE,
                  hover_color=theme.SURFACE_2, text_color=theme.MUTED,
                  command=lambda: app.reload_versions(force=True)
                  ).pack(side="left", padx=(8, 0))

    rows = ctk.CTkScrollableFrame(page, fg_color="transparent")
    rows.pack(fill="both", expand=True)

    def refresh():
        _fill_versions(app, rows, search.get(), current.get())

    entry.bind("<KeyRelease>", lambda _e: refresh())
    filters.configure(command=lambda _v: refresh())
    app.refresh_library = refresh
    refresh()


def _fill_versions(app, rows, query, kind):
    for child in rows.winfo_children():
        child.destroy()
    merged = dict(app.versions)
    merged.update(app.local_profiles)
    items = []
    query = query.strip().lower()
    for vid, entry in merged.items():
        etype = entry.get("type", "release")
        if kind == "Release" and etype != "release":
            continue
        if kind == "Snapshot" and etype == "release":
            continue
        if kind == "Installed" and vid not in app.local_profiles:
            continue
        if query and query not in vid.lower():
            continue
        items.append((vid, entry))
    if not items:
        ctk.CTkLabel(rows, text="No versions match your search.", font=app.fonts["body"],
                     text_color=theme.MUTED).pack(pady=24)
        return
    for vid, entry in items[:60]:
        card = theme.card(rows)
        card.pack(fill="x", pady=4)
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=9)
        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True)

        line = ctk.CTkFrame(info, fg_color="transparent")
        line.pack(fill="x")
        ctk.CTkLabel(line, text=vid, font=app.fonts["h1"], text_color=theme.TEXT
                     ).pack(side="left")
        etype = entry.get("type", "release")
        color = theme.RED if etype != "release" else theme.BLUE
        dim = theme.RED_DIM if etype != "release" else theme.BLUE_DIM
        theme.badge(line, etype.replace("old_", ""), color, dim,
                    app.fonts["tiny"]).pack(side="left", padx=10)
        if vid in app.local_profiles:
            theme.badge(line, "INSTALLED", theme.BLUE, theme.BLUE_DIM,
                        app.fonts["tiny"]).pack(side="left")

        date = (entry.get("releaseTime") or "")[:10]
        ctk.CTkLabel(info, text=f"Minecraft {vid}" + (f" · {date}" if date else ""),
                     font=app.fonts["small"], text_color=theme.MUTED,
                     anchor="w").pack(fill="x")

        theme.primary_button(row, "▶ Play", command=lambda v=vid: app.play_version(v),
                             width=80, height=30).pack(side="right")
        theme.secondary_button(row, "Select",
                               command=lambda v=vid: app.version_var.set(v),
                               width=70, height=30).pack(side="right", padx=8)
        if vid in app.local_profiles:
            theme.ghost_button(row, "✕", command=lambda v=vid: app.delete_profile(v),
                               width=30, height=30, text_color=theme.RED_HOVER,
                               hover_color=theme.RED_DIM
                               ).pack(side="right", padx=(8, 0))
    if len(items) > 60:
        ctk.CTkLabel(rows, text=f"Showing 60 of {len(items)} - use the search to narrow "
                     "down.", font=app.fonts["tiny"], text_color=theme.MUTED).pack(pady=10)


# ---------------------------------------------------------------- skins
def skins(app, page):
    _page_title(app, page, "Skins", "Preview and change your character.")

    body = ctk.CTkFrame(page, fg_color="transparent")
    body.pack(fill="both", expand=True)
    body.grid_columnconfigure(0, weight=1)
    body.grid_columnconfigure(1, weight=1)
    body.grid_rowconfigure(0, weight=1)

    preview = theme.card(body)
    preview.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
    canvas = tk.Canvas(preview, bg=theme.GLASS, highlightthickness=0, height=280)
    canvas.pack(fill="both", expand=True, padx=16, pady=16)
    canvas.bind("<Configure>", lambda e: app.refresh_skin())
    ctk.CTkLabel(preview, textvariable=app.account_var, font=app.fonts["h2"],
                 text_color=theme.TEXT).pack(pady=(0, 4))
    ctk.CTkLabel(preview, text="Live preview · 64×64", font=app.fonts["small"],
                 text_color=theme.MUTED).pack(pady=(0, 14))

    options = theme.card(body)
    options.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
    ctk.CTkLabel(options, text="Skin model", font=app.fonts["h2"], text_color=theme.TEXT,
                 anchor="w").pack(fill="x", padx=16, pady=(16, 6))
    model = ctk.CTkSegmentedButton(options, values=["Classic", "Slim"],
                                  font=app.fonts["body"], height=32,
                                  selected_color=theme.BLUE,
                                  selected_hover_color=theme.BLUE_HOVER,
                                  unselected_color=theme.SURFACE_2,
                                  unselected_hover_color=theme.BORDER,
                                  text_color=theme.TEXT)
    model.pack(fill="x", padx=16)
    model.set("Classic")
    model.configure(command=lambda _v: app.refresh_skin())

    ctk.CTkLabel(options, text="Skin file (.png, 64×64)", font=app.fonts["h2"],
                 text_color=theme.TEXT, anchor="w").pack(fill="x", padx=16, pady=(18, 6))
    skin_path = tk.StringVar()
    existing = app.local_skin_path()
    if existing.exists():
        skin_path.set(str(existing))
    app.skin_path_var = skin_path
    app.skin_canvas = canvas
    app.refresh_skin = lambda: _draw_skin(canvas, skin_path.get(), model.get(),
                                          app.cape_path_var.get())
    skin_path.trace_add("write", lambda *_: app.refresh_skin())
    entry_row = ctk.CTkFrame(options, fg_color="transparent")
    entry_row.pack(fill="x", padx=16)
    ctk.CTkEntry(entry_row, textvariable=skin_path, placeholder_text="Choose a skin file…",
                 fg_color=theme.SURFACE_2, border_color=theme.BORDER,
                 text_color=theme.TEXT, font=app.fonts["body"]).pack(side="left", fill="x",
                                                                    expand=True)
    ctk.CTkButton(entry_row, text="Browse", width=70, height=30, corner_radius=8,
                  font=app.fonts["small"], fg_color=theme.SURFACE_2,
                  hover_color=theme.BORDER, text_color=theme.TEXT,
                  command=lambda: _pick_skin(skin_path)).pack(side="left", padx=(6, 0))
    theme.primary_button(options, "Upload skin",
                         command=lambda: app.upload_skin(skin_path.get(), model.get().lower())
                         ).pack(fill="x", padx=16, pady=(10, 8))
    theme.secondary_button(options, "Install skin mod (Fabric)",
                           command=app.install_skin_mod
                           ).pack(fill="x", padx=16, pady=(0, 4))
    theme.ghost_button(options, "Publish skin to our server",
                       command=app.publish_skin
                       ).pack(fill="x", padx=16, pady=(0, 4))
    ctk.CTkLabel(options, text="Cape (كيب)", font=app.fonts["h2"],
                 text_color=theme.TEXT, anchor="w").pack(fill="x", padx=16, pady=(12, 6))
    cape_path = tk.StringVar()
    existing_cape = app.local_cape_path()
    if existing_cape.exists():
        cape_path.set(str(existing_cape))
    app.cape_path_var = cape_path
    cape_row = ctk.CTkFrame(options, fg_color="transparent")
    cape_row.pack(fill="x", padx=16)
    theme.entry(cape_row, placeholder="Choose a cape PNG (64×32)…",
                textvariable=cape_path).pack(side="left", fill="x", expand=True)
    theme.ghost_button(cape_row, "Browse",
                       command=lambda: _pick_cape(cape_path), width=68
                       ).pack(side="left", padx=(6, 0))
    cape_actions = ctk.CTkFrame(options, fg_color="transparent")
    cape_actions.pack(fill="x", padx=16, pady=(6, 0))
    theme.secondary_button(cape_actions, "Set cape",
                           command=lambda: app.set_cape(cape_path.get())
                           ).pack(side="left", padx=(0, 6))
    theme.ghost_button(cape_actions, "Remove",
                       command=app.clear_cape, text_color=theme.RED_HOVER,
                       hover_color=theme.RED_DIM).pack(side="left")
    cape_list = ctk.CTkFrame(options, fg_color="transparent")
    cape_list.pack(fill="x", padx=16, pady=(4, 0))

    def refresh_cape_list():
        for child in cape_list.winfo_children():
            child.destroy()
        capes = skinlib.list_capes(app.data_dir / "skins")
        if not capes:
            return
        for file in capes[:6]:
            row = ctk.CTkFrame(cape_list, fg_color=theme.SURFACE_2,
                               corner_radius=theme.RADIUS_CHIP)
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=file.stem, font=app.fonts["small"],
                         text_color=theme.TEXT, anchor="w").pack(side="left",
                                                                padx=10, pady=3)
            theme.ghost_button(row, "Use", width=44, height=22,
                               command=lambda p=file: app.set_cape(p)
                               ).pack(side="right", padx=4)

    app.refresh_cape_list = refresh_cape_list
    refresh_cape_list()
    cape_path.trace_add("write", lambda *_: app.refresh_skin())

    ctk.CTkLabel(options, text="Look up a player", font=app.fonts["h2"],
                 text_color=theme.TEXT, anchor="w").pack(fill="x", padx=16, pady=(10, 6))
    lookup_row = ctk.CTkFrame(options, fg_color="transparent")
    lookup_row.pack(fill="x", padx=16)
    name_entry = ctk.CTkEntry(lookup_row, placeholder_text="Minecraft username",
                             fg_color=theme.SURFACE_2, border_color=theme.BORDER,
                             text_color=theme.TEXT, font=app.fonts["body"])
    name_entry.pack(side="left", fill="x", expand=True)
    theme.secondary_button(lookup_row, "Find",
                           command=lambda: app.lookup_skin(name_entry.get()),
                           width=60).pack(side="left", padx=(6, 0))

    ctk.CTkLabel(options, text="Skin library", font=app.fonts["h2"],
                 text_color=theme.TEXT, anchor="w").pack(fill="x", padx=16, pady=(12, 6))
    skin_list = ctk.CTkScrollableFrame(options, fg_color="transparent", height=110)
    skin_list.pack(fill="both", expand=True, padx=10)

    def refresh_skin_list():
        for child in skin_list.winfo_children():
            child.destroy()
        files = skinlib.list_local_skins(app.data_dir / "skins")
        if not files:
            ctk.CTkLabel(skin_list, text="No saved skins yet.", font=app.fonts["small"],
                         text_color=theme.MUTED).pack(pady=10)
            return
        for file in files:
            row = ctk.CTkFrame(skin_list, fg_color=theme.SURFACE_2, corner_radius=8)
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=file.stem, font=app.fonts["small"],
                         text_color=theme.TEXT, anchor="w").pack(side="left", padx=10, pady=4)
            ctk.CTkButton(row, text="Use", width=44, height=24, corner_radius=6,
                          font=app.fonts["tiny"], fg_color=theme.BLUE_DIM,
                          hover_color=theme.BLUE, text_color=theme.BLUE_HOVER,
                          command=lambda p=file: app.use_skin(p)).pack(side="right", padx=4)
            ctk.CTkButton(row, text="View", width=40, height=24, corner_radius=6,
                          font=app.fonts["tiny"], fg_color="transparent",
                          hover_color=theme.SURFACE, text_color=theme.MUTED,
                          command=lambda p=file: skin_path.set(str(p))).pack(side="right")

    app.refresh_skin_list = refresh_skin_list
    refresh_skin_list()

    ctk.CTkLabel(options, text="Offline (cracked) skins are saved on this PC and previewed "
                 "here. In-game they need a skin plugin on the server or a client skin mod.\n"
                 "Microsoft accounts upload directly to Mojang.",
                 font=app.fonts["small"], text_color=theme.MUTED, justify="left",
                 anchor="w").pack(fill="x", padx=16, pady=12)


def _pick_cape(variable):
    path = filedialog.askopenfilename(filetypes=[("PNG image", "*.png")])
    if path:
        variable.set(path)


def _pick_skin(variable):
    path = filedialog.askopenfilename(filetypes=[("PNG image", "*.png")])
    if path:
        variable.set(path)


def _draw_skin(canvas, skin_path="", model="Classic", cape_path=""):
    canvas.delete("all")
    width, height = canvas.winfo_width(), canvas.winfo_height()
    if width < 20 or height < 20:
        return
    scale = max(4, min(9, int(min(width / 24, height / 26))))
    ox = width // 2 - 8 * scale
    oy = height // 2 - 12 * scale
    canvas.create_oval(ox - 2 * scale, oy + 24 * scale, ox + 18 * scale,
                       oy + 26 * scale, fill="#0b0b0f", outline="")

    if cape_path:
        try:
            cape = PilImage.open(cape_path).convert("RGBA")
            cw, ch = cape.width // 64, cape.height // 32
            for j in range(ch):
                for i in range(cw):
                    r, g, b, a = cape.getpixel((i * 64 + cw // 2, j * 32 + ch // 2))
                    if a == 0:
                        continue
                    canvas.create_rectangle(
                        ox + (i - 1) * scale, oy + (8 + j) * scale,
                        ox + i * scale, oy + (9 + j) * scale,
                        fill="#%02x%02x%02x" % (r, g, b), outline="")
        except OSError:
            pass

    image = None
    if skin_path:
        try:
            image = PilImage.open(skin_path).convert("RGBA")
        except OSError:
            image = None
    if image is not None and image.width >= 64 and image.height >= 32:
        _draw_textured(canvas, image, ox, oy, scale, model == "Slim")
    else:
        _draw_default(canvas, ox, oy, scale)


def _draw_textured(canvas, image, ox, oy, scale, slim=False):
    modern = image.height >= 64
    arm = 3 if slim else 4

    def part(sx, sy, sw, sh, dx, dy):
        for j in range(sh):
            for i in range(sw):
                r, g, b, alpha = image.getpixel((sx + i, sy + j))
                if alpha == 0:
                    continue
                canvas.create_rectangle(ox + (dx + i) * scale, oy + (dy + j) * scale,
                                        ox + (dx + i + 1) * scale,
                                        oy + (dy + j + 1) * scale,
                                        fill="#%02x%02x%02x" % (r, g, b), outline="")

    # base layer
    part(8, 8, 8, 8, 4, 0)              # head
    part(20, 20, 8, 12, 4, 8)           # body
    part(44, 20, arm, 12, 4 - arm, 8)   # right arm
    part(4, 20, 4, 12, 4, 20)           # right leg
    if modern:
        part(36, 52, arm, 12, 12, 8)    # left arm
        part(20, 52, 4, 12, 8, 20)      # left leg
    else:
        part(44, 20, arm, 12, 12, 8)    # mirror legacy layout
        part(4, 20, 4, 12, 8, 20)
    if not modern:
        return
    # overlay layer: hat, jacket, sleeves, pants
    part(40, 8, 8, 8, 4, 0)
    part(20, 36, 8, 12, 4, 8)
    part(44, 36, arm, 12, 4 - arm, 8)
    part(52, 52, arm, 12, 12, 8)
    part(4, 36, 4, 12, 4, 20)
    part(4, 52, 4, 12, 8, 20)


def _draw_default(canvas, ox, oy, scale):
    hair, skin, eye = "#3a2a1e", "#c98d62", "#241812"
    shirt, shirt_dark = "#2aa3a3", "#1d7c7c"
    pants, shoe = "#3b4a8c", "#26262b"

    def px(x, y, w, h, color):
        canvas.create_rectangle(ox + x * scale, oy + y * scale,
                                ox + (x + w) * scale, oy + (y + h) * scale,
                                fill=color, outline="")

    px(4, 0, 8, 3, hair)
    px(3, 2, 10, 1, hair)
    px(4, 3, 8, 5, skin)
    px(5, 5, 1, 1, eye)
    px(10, 5, 1, 1, eye)
    px(4, 8, 8, 7, shirt)
    px(4, 8, 8, 1, shirt_dark)
    px(2, 8, 2, 6, shirt)
    px(12, 8, 2, 6, shirt)
    px(2, 14, 2, 2, skin)
    px(12, 14, 2, 2, skin)
    for lx in (4, 8):
        px(lx, 15, 4, 6, pants)
        px(lx, 21, 4, 2, shoe)
