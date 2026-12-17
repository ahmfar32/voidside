"""Settings page: memory slider, install paths and launcher options."""
import customtkinter as ctk

import theme


def _card(app, page, title, subtitle=None):
    card = theme.card(page)
    card.pack(fill="x", pady=(0, 12))
    head = ctk.CTkFrame(card, fg_color="transparent")
    head.pack(fill="x", padx=16, pady=(14, 0))
    ctk.CTkLabel(head, text=title, font=app.fonts["h2"], text_color=theme.TEXT,
                 anchor="w").pack(fill="x")
    if subtitle:
        ctk.CTkLabel(head, text=subtitle, font=app.fonts["small"],
                     text_color=theme.MUTED, anchor="w").pack(fill="x")
    return card


def build(app, page):
    content = ctk.CTkScrollableFrame(page, fg_color="transparent")
    content.pack(fill="both", expand=True)
    page = content

    head = ctk.CTkFrame(page, fg_color="transparent")
    head.pack(fill="x", pady=(0, 14))
    ctk.CTkLabel(head, text="Settings", font=app.fonts["hero"], text_color=theme.TEXT,
                 anchor="w").pack(fill="x")
    ctk.CTkLabel(head, text="Tune performance and where the game lives.",
                 font=app.fonts["body"], text_color=theme.MUTED, anchor="w").pack(fill="x")

    # ------------------------------------------------------------ memory
    mem = _card(app, page, "Memory allocation",
                "How much RAM Minecraft may use. 4–8 GB is plenty for vanilla.")
    row = ctk.CTkFrame(mem, fg_color="transparent")
    row.pack(fill="x", padx=16, pady=(10, 0))
    ctk.CTkLabel(row, text="Allocated RAM", font=app.fonts["body"],
                 text_color=theme.MUTED).pack(side="left")
    app.ram_label = ctk.CTkLabel(row, text="", font=app.fonts["h2"],
                                text_color=theme.BLUE)
    app.ram_label.pack(side="right")

    def on_ram(value):
        app.ram_label.configure(text=f"{value / 1024:.1f} GB")

    app.ram_slider = ctk.CTkSlider(
        mem, from_=1024, to=16384, number_of_steps=30,
        variable=app.ram_var, command=on_ram,
        progress_color=theme.RED, button_color=theme.RED,
        button_hover_color=theme.RED_HOVER, fg_color=theme.SURFACE_2,
        height=18)
    app.ram_slider.pack(fill="x", padx=16, pady=(8, 6))
    on_ram(app.ram_var.get())
    scale = ctk.CTkFrame(mem, fg_color="transparent")
    scale.pack(fill="x", padx=16, pady=(0, 14))
    ctk.CTkLabel(scale, text="1 GB", font=app.fonts["tiny"],
                 text_color=theme.MUTED).pack(side="left")
    ctk.CTkLabel(scale, text="16 GB", font=app.fonts["tiny"],
                 text_color=theme.MUTED).pack(side="right")

    # ------------------------------------------------------------ paths
    paths = _card(app, page, "Installation paths")
    _path_row(app, paths, "Game directory", app.game_dir_var, app.browse_game_dir,
              open_dir=True)
    _path_row(app, paths, "Java executable", app.java_var, app.browse_java, auto=True)

    # ------------------------------------------------------------ options
    opts = _card(app, page, "Launcher")
    for text, var, command in (
            ("Show snapshots in the version list", app.snap_var, app.reload_versions),
            ("Keep the launcher open while playing", app.keep_open_var, None)):
        row = ctk.CTkFrame(opts, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(row, text=text, font=app.fonts["body"],
                     text_color=theme.TEXT).pack(side="left")
        ctk.CTkSwitch(row, text="", variable=var, width=44, command=command,
                      progress_color=theme.BLUE, button_color=theme.TEXT,
                      button_hover_color=theme.BLUE_HOVER,
                      fg_color=theme.SURFACE_2).pack(side="right")
    ctk.CTkFrame(opts, fg_color="transparent", height=8).pack()

    community = _card(app, page, "Community", "Your Discord server and YouTube channel.")
    _link_row(app, community, "Discord invite", app.discord_var, app.open_discord)
    _link_row(app, community, "YouTube channel", app.youtube_var, app.open_youtube)
    ctk.CTkLabel(community, text="Feedback webhook (Discord)", font=app.fonts["small"],
                 text_color=theme.MUTED, anchor="w").pack(fill="x", padx=16, pady=(10, 4))
    ctk.CTkEntry(community, textvariable=app.webhook_var, font=app.fonts["body"],
                 placeholder_text="https://discord.com/api/webhooks/...",
                 fg_color=theme.SURFACE_2, border_color=theme.BORDER,
                 text_color=theme.TEXT).pack(fill="x", padx=16, pady=(0, 12))
    ctk.CTkLabel(community, text="Skin server URL", font=app.fonts["small"],
                 text_color=theme.MUTED, anchor="w").pack(fill="x", padx=16, pady=(0, 4))
    ctk.CTkEntry(community, textvariable=app.skin_server_var, font=app.fonts["body"],
                 placeholder_text="https://voidside-skins.you.workers.dev",
                 fg_color=theme.SURFACE_2, border_color=theme.BORDER,
                 text_color=theme.TEXT).pack(fill="x", padx=16, pady=(0, 12))

    foot = ctk.CTkFrame(page, fg_color="transparent")
    foot.pack(fill="x")
    ctk.CTkButton(foot, text="Save settings", font=app.fonts["h2"], height=40,
                  width=170, corner_radius=10, fg_color=theme.RED,
                  hover_color=theme.RED_HOVER, command=app.save_settings).pack(side="right")
    app.saved_label = ctk.CTkLabel(foot, text="", font=app.fonts["small"],
                                  text_color=theme.BLUE)
    app.saved_label.pack(side="right", padx=12)


def _path_row(app, parent, label, variable, browse, auto=False, open_dir=False):
    ctk.CTkLabel(parent, text=label, font=app.fonts["small"], text_color=theme.MUTED,
                 anchor="w").pack(fill="x", padx=16, pady=(10, 4))
    row = ctk.CTkFrame(parent, fg_color="transparent")
    row.pack(fill="x", padx=16, pady=(0, 4))
    ctk.CTkEntry(row, textvariable=variable, font=app.fonts["body"],
                 fg_color=theme.SURFACE_2, border_color=theme.BORDER,
                 text_color=theme.TEXT).pack(side="left", fill="x", expand=True)
    ctk.CTkButton(row, text="Browse", width=70, height=30, corner_radius=8,
                  font=app.fonts["small"], fg_color=theme.SURFACE_2,
                  hover_color=theme.BORDER, text_color=theme.TEXT,
                  command=browse).pack(side="left", padx=(6, 0))
    if open_dir:
        ctk.CTkButton(row, text="Open", width=60, height=30, corner_radius=8,
                      font=app.fonts["small"], fg_color=theme.SURFACE_2,
                      hover_color=theme.BORDER, text_color=theme.TEXT,
                      command=app.open_game_dir).pack(side="left", padx=(6, 0))
    if auto:
        ctk.CTkButton(row, text="Auto-detect", width=88, height=30, corner_radius=8,
                      font=app.fonts["small"], fg_color=theme.BLUE_DIM,
                      hover_color=theme.BLUE, text_color=theme.BLUE_HOVER,
                      command=app.detect_java).pack(side="left", padx=(6, 0))
        ctk.CTkButton(row, text="Download", width=80, height=30, corner_radius=8,
                      font=app.fonts["small"], fg_color=theme.RED_DIM,
                      hover_color=theme.RED, text_color=theme.RED_HOVER,
                      command=app.download_java).pack(side="left", padx=(6, 0))
    ctk.CTkFrame(parent, fg_color="transparent", height=6).pack()


def _link_row(app, parent, label, variable, open_command):
    ctk.CTkLabel(parent, text=label, font=app.fonts["small"], text_color=theme.MUTED,
                 anchor="w").pack(fill="x", padx=16, pady=(10, 4))
    row = ctk.CTkFrame(parent, fg_color="transparent")
    row.pack(fill="x", padx=16, pady=(0, 4))
    ctk.CTkEntry(row, textvariable=variable, font=app.fonts["body"],
                 fg_color=theme.SURFACE_2, border_color=theme.BORDER,
                 text_color=theme.TEXT).pack(side="left", fill="x", expand=True)
    ctk.CTkButton(row, text="Open", width=60, height=30, corner_radius=8,
                  font=app.fonts["small"], fg_color=theme.BLUE_DIM,
                  hover_color=theme.BLUE, text_color=theme.BLUE_HOVER,
                  command=open_command).pack(side="left", padx=(6, 0))
