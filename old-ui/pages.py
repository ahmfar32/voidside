"""Layout and page builders for SubCraft (dark, SKLauncher-inspired)."""
import tkinter as tk
from tkinter import ttk

import theme
from theme import FlatButton, card


# ---------------------------------------------------------------- chrome
def sidebar(app):
    side = tk.Frame(app.root, bg=theme.SIDEBAR, width=64)
    side.grid(row=0, column=0, sticky="ns")
    side.pack_propagate(False)
    logo = tk.Canvas(side, width=40, height=40, bg=theme.SIDEBAR, highlightthickness=0)
    theme.draw_block(logo, 4, 4, 32, "grass")
    logo.pack(pady=(18, 22))
    for key, glyph in (("home", "⌂"), ("versions", "▦"), ("account", "☺"), ("settings", "⚙")):
        btn = tk.Label(side, text=glyph, font=(theme.FONT, 16), bg=theme.SIDEBAR,
                       fg=theme.MUTED, width=3, pady=10, cursor="hand2")
        btn.pack(pady=3)
        btn.bind("<Button-1>", lambda e, k=key: app.show_page(k))
        app.nav_buttons[key] = btn


def header(app, parent):
    head = tk.Frame(parent, bg=theme.BG)
    head.grid(row=0, column=0, sticky="ew", pady=(0, 10))
    tk.Label(head, text="SubCraft Launcher", bg=theme.BG, fg=theme.TEXT,
             font=(theme.FONT, 16, "bold")).pack(side="left")
    tk.Label(head, text=" Beta ", bg=theme.CARD, fg=theme.MUTED,
             font=(theme.FONT, 8, "bold")).pack(side="left", padx=8, pady=2)


# ---------------------------------------------------------------- pages
def home(app, page):
    tk.Label(page, text="Play Minecraft", bg=theme.BG, fg=theme.TEXT,
             font=(theme.FONT, 24, "bold"), anchor="w").pack(fill="x")
    tk.Label(page, text="Pick a version and jump in", bg=theme.BG, fg=theme.MUTED,
             font=(theme.FONT, 11), anchor="w").pack(fill="x", pady=(0, 14))

    quick = card(page)
    quick.pack(fill="x", pady=(0, 12))
    row = tk.Frame(quick, bg=theme.CARD)
    row.pack(fill="x", padx=14, pady=12)
    tk.Label(row, text="Quick Play", bg=theme.CARD, fg=theme.MUTED,
             font=(theme.FONT, 10, "bold")).pack(side="left", padx=(0, 10))
    app.chips_row = tk.Frame(row, bg=theme.CARD)
    app.chips_row.pack(side="left", fill="x", expand=True)
    FlatButton(row, text="All versions →", command=lambda: app.show_page("versions"),
               padx=8, pady=4, size=9).pack(side="right")

    play = card(page)
    play.pack(fill="x", pady=(0, 12))
    inner = tk.Frame(play, bg=theme.CARD)
    inner.pack(fill="x", padx=16, pady=14)
    left = tk.Frame(inner, bg=theme.CARD)
    left.pack(side="left", fill="x", expand=True)
    tk.Label(left, text="SELECTED VERSION", bg=theme.CARD, fg=theme.MUTED,
             font=(theme.FONT, 8, "bold"), anchor="w").pack(fill="x")
    app.selected_label = tk.Label(left, text="–", bg=theme.CARD, fg=theme.TEXT,
                                  font=(theme.FONT, 20, "bold"), anchor="w")
    app.selected_label.pack(fill="x")
    app.player_label = tk.Label(left, text="", bg=theme.CARD, fg=theme.MUTED, anchor="w")
    app.player_label.pack(fill="x")
    app.play_btn = FlatButton(inner, text="▶  PLAY", command=app.play, accent=True,
                              padx=34, pady=14, size=12, bold=True)
    app.play_btn.pack(side="right")

    console = card(page)
    console.pack(fill="both", expand=True)
    top = tk.Frame(console, bg=theme.CARD)
    top.pack(fill="x", padx=14, pady=(10, 4))
    tk.Label(top, text="Console", bg=theme.CARD, fg=theme.MUTED,
             font=(theme.FONT, 9, "bold")).pack(side="left")
    FlatButton(top, text="Clear", command=app.clear_log, padx=8, pady=2,
               size=8).pack(side="right")
    app.log_text = tk.Text(console, height=7, state="disabled", bg="#0e0e12",
                           fg="#cfcfd6", insertbackground="white",
                           font=(theme.MONO, 9), relief="flat", wrap="word",
                           highlightthickness=0)
    app.log_text.pack(fill="both", expand=True, padx=14, pady=(0, 12))


def versions(app, page):
    tk.Label(page, text="Versions", bg=theme.BG, fg=theme.TEXT,
             font=(theme.FONT, 24, "bold"), anchor="w").pack(fill="x")
    tk.Label(page, text="Every release and snapshot from Mojang", bg=theme.BG,
             fg=theme.MUTED, font=(theme.FONT, 11), anchor="w").pack(fill="x", pady=(0, 12))

    toolbar = tk.Frame(page, bg=theme.BG)
    toolbar.pack(fill="x", pady=(0, 10))
    app.search_var = tk.StringVar()
    entry = ttk.Entry(toolbar, textvariable=app.search_var, style="Dark.TEntry")
    entry.pack(side="left", fill="x", expand=True, ipady=4)
    entry.bind("<KeyRelease>", lambda e: app.fill_version_list())
    app.snap_var = tk.BooleanVar(value=app.cfg["snapshots"])
    ttk.Checkbutton(toolbar, text="Snapshots", variable=app.snap_var,
                    style="Dark.TCheckbutton", command=app.reload_versions_async
                    ).pack(side="left", padx=10)
    FlatButton(toolbar, text="Refresh", command=app.reload_versions_async,
               padx=10, pady=4, size=9).pack(side="left")

    listcard = card(page)
    listcard.pack(fill="both", expand=True)
    app.version_list = tk.Listbox(listcard, bg=theme.CARD, fg=theme.TEXT,
                                  selectbackground=theme.ACCENT, selectforeground="white",
                                  font=(theme.FONT, 10), relief="flat",
                                  highlightthickness=0, activestyle="none")
    scroll = ttk.Scrollbar(listcard, command=app.version_list.yview)
    app.version_list.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y", pady=6, padx=(0, 4))
    app.version_list.pack(fill="both", expand=True, padx=6, pady=6)
    app.version_list.bind("<<ListboxSelect>>", app.on_version_select)
    app.version_list.bind("<Double-Button-1>", lambda e: app.show_page("home"))

    foot = tk.Frame(page, bg=theme.BG)
    foot.pack(fill="x", pady=(10, 0))
    FlatButton(foot, text="Use this version", accent=True,
               command=lambda: app.show_page("home")).pack(side="right")


def account(app, page):
    tk.Label(page, text="Account", bg=theme.BG, fg=theme.TEXT,
             font=(theme.FONT, 24, "bold"), anchor="w").pack(fill="x")
    tk.Label(page, text="Microsoft account or offline player", bg=theme.BG,
             fg=theme.MUTED, font=(theme.FONT, 11), anchor="w").pack(fill="x", pady=(0, 12))

    login = card(page)
    login.pack(fill="x", pady=(0, 12))
    inner = tk.Frame(login, bg=theme.CARD)
    inner.pack(fill="x", padx=16, pady=14)
    app.account_label = tk.Label(inner, text="Not signed in", bg=theme.CARD,
                                 fg=theme.TEXT, font=(theme.FONT, 14, "bold"), anchor="w")
    app.account_label.pack(fill="x")
    app.account_hint = tk.Label(inner, text="Sign in to play on online servers.",
                                bg=theme.CARD, fg=theme.MUTED, anchor="w")
    app.account_hint.pack(fill="x", pady=(2, 10))
    btns = tk.Frame(inner, bg=theme.CARD)
    btns.pack(fill="x")
    app.login_btn = FlatButton(btns, text="Sign in with Microsoft",
                               command=app.login_microsoft, accent=True)
    app.login_btn.pack(side="left")
    app.logout_btn = FlatButton(btns, text="Sign out", command=app.logout,
                               padx=12, pady=8)
    app.logout_btn.pack(side="left", padx=8)

    offline = card(page)
    offline.pack(fill="x")
    row = tk.Frame(offline, bg=theme.CARD)
    row.pack(fill="x", padx=16, pady=14)
    tk.Label(row, text="Offline name", bg=theme.CARD, fg=theme.MUTED,
             font=(theme.FONT, 9, "bold")).pack(anchor="w")
    line = tk.Frame(row, bg=theme.CARD)
    line.pack(fill="x", pady=(6, 0))
    app.offline_name = tk.StringVar(value=app.account["name"] if app.account else "Player")
    ttk.Entry(line, textvariable=app.offline_name, style="Dark.TEntry",
              width=24).pack(side="left", ipady=4)
    FlatButton(line, text="Use offline", command=app.use_offline,
               padx=12, pady=6, size=9).pack(side="left", padx=8)


def settings(app, page):
    tk.Label(page, text="Settings", bg=theme.BG, fg=theme.TEXT,
             font=(theme.FONT, 24, "bold"), anchor="w").pack(fill="x")
    tk.Label(page, text="Memory, Java and game files", bg=theme.BG,
             fg=theme.MUTED, font=(theme.FONT, 11), anchor="w").pack(fill="x", pady=(0, 12))

    box = card(page)
    box.pack(fill="x")
    grid = tk.Frame(box, bg=theme.CARD)
    grid.pack(fill="x", padx=14, pady=12)
    grid.grid_columnconfigure(1, weight=1)

    def label(row, text):
        tk.Label(grid, text=text, bg=theme.CARD, fg=theme.MUTED, anchor="w",
                 font=(theme.FONT, 9, "bold")).grid(row=row, column=0, sticky="w",
                                                   padx=(0, 12), pady=7)

    label(0, "Memory (RAM, MB)")
    app.ram_var = tk.StringVar(value=str(app.cfg["ram"]))
    ttk.Spinbox(grid, from_=1024, to=32768, increment=512, width=9,
                textvariable=app.ram_var, style="Dark.TSpinbox").grid(row=0, column=1, sticky="w")

    label(1, "Java executable")
    app.java_var = tk.StringVar(value=app.cfg["java"])
    ttk.Entry(grid, textvariable=app.java_var, style="Dark.TEntry").grid(
        row=1, column=1, sticky="ew", pady=7, ipady=3)
    FlatButton(grid, text="Browse", command=app.browse_java, padx=8, pady=4,
               size=9).grid(row=1, column=2, padx=4)
    FlatButton(grid, text="Download Java", command=app.download_java_async,
               padx=8, pady=4, size=9).grid(row=1, column=3, padx=(4, 0))

    label(2, "Game folder")
    app.game_dir_var = tk.StringVar(value=app.cfg["game_dir"])
    ttk.Entry(grid, textvariable=app.game_dir_var, style="Dark.TEntry").grid(
        row=2, column=1, sticky="ew", pady=7, ipady=3)
    FlatButton(grid, text="Browse", command=app.browse_game_dir, padx=8, pady=4,
               size=9).grid(row=2, column=2, padx=4)

    tk.Label(page, text="Java 17+ is required for modern versions. The launcher can "
                        "download Temurin 21 for you.",
             bg=theme.BG, fg=theme.MUTED, font=(theme.FONT, 9), anchor="w",
             justify="left").pack(fill="x", pady=10)


# ---------------------------------------------------------------- right panel
def right_panel(app):
    panel = tk.Frame(app.root, bg=theme.PANEL, width=250)
    panel.grid(row=0, column=2, sticky="ns", padx=(8, 12), pady=12)
    panel.pack_propagate(False)

    tk.Label(panel, text="News", bg=theme.PANEL, fg=theme.TEXT,
             font=(theme.FONT, 12, "bold"), anchor="w").pack(fill="x", padx=14, pady=(14, 8))
    news = [
        ("Welcome to SubCraft", "A tiny launcher that downloads Minecraft straight "
         "from Mojang and launches it.", "TODAY"),
        ("Java 21 recommended", "Modern versions need Java 17+. Download Temurin 21 "
         "from Settings.", "DEC 10"),
        ("Offline mode", "No account? Set a player name on the Account page.", "DEC 2"),
    ]
    for title, body, date in news:
        item = tk.Frame(panel, bg=theme.CARD)
        item.pack(fill="x", padx=12, pady=5)
        tk.Label(item, text=title, bg=theme.CARD, fg=theme.TEXT,
                 font=(theme.FONT, 10, "bold"), anchor="w", wraplength=200,
                 justify="left").pack(fill="x", padx=10, pady=(8, 2))
        tk.Label(item, text=body, bg=theme.CARD, fg=theme.MUTED, font=(theme.FONT, 8),
                 wraplength=200, justify="left", anchor="w").pack(fill="x", padx=10)
        tk.Label(item, text=date, bg=theme.CARD, fg=theme.MUTED, font=(theme.FONT, 7, "bold"),
                 anchor="w").pack(fill="x", padx=10, pady=(4, 8))

    status = tk.Frame(panel, bg=theme.CARD, highlightbackground=theme.BORDER,
                      highlightthickness=1)
    status.pack(side="bottom", fill="x", padx=12, pady=12)
    tk.Label(status, text="STATUS", bg=theme.CARD, fg=theme.MUTED,
             font=(theme.FONT, 8, "bold"), anchor="w").pack(fill="x", padx=12, pady=(10, 4))
    app.status_account = tk.Label(status, text="Account: none", bg=theme.CARD,
                                  fg=theme.TEXT, font=(theme.FONT, 9), anchor="w")
    app.status_account.pack(fill="x", padx=12)
    app.status_version = tk.Label(status, text="Version: –", bg=theme.CARD,
                                  fg=theme.TEXT, font=(theme.FONT, 9), anchor="w")
    app.status_version.pack(fill="x", padx=12)
    app.status_state = tk.Label(status, text="● Ready", bg=theme.CARD,
                                fg=theme.GREEN, font=(theme.FONT, 9), anchor="w")
    app.status_state.pack(fill="x", padx=12, pady=(0, 10))
