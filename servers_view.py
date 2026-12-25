"""Servers page: popular Minecraft servers with one-click join."""
import threading
import time
import tkinter as tk

import customtkinter as ctk

import server_ping
import theme

_STATUS_CACHE = {}

HOST_URL = "https://mightycraft.ahmfar32.workers.dev/"

SERVERS = [
    {"name": "Hypixel", "ip": "mc.hypixel.net", "kind": "Premium",
     "desc": "Minigames · BedWars · SkyBlock", "block": "gold"},
    {"name": "CubeCraft", "ip": "play.cubecraft.net", "kind": "Premium",
     "desc": "Minigames · Bedrock crossplay", "block": "diamond"},
    {"name": "Wynncraft", "ip": "play.wynncraft.com", "kind": "Premium",
     "desc": "MMORPG adventure", "block": "emerald"},
    {"name": "Minehut", "ip": "mc.minehut.com", "kind": "Premium",
     "desc": "Free server hosting lobby", "block": "stone"},
    {"name": "2b2t", "ip": "2b2t.org", "kind": "Premium",
     "desc": "The oldest anarchy server", "block": "dirt"},
    {"name": "MineBerry", "ip": "go.mineberry.org", "kind": "Cracked",
     "desc": "BedWars · SkyWars · Survival", "block": "redstone"},
    {"name": "PikaNetwork", "ip": "msc.pika.host", "kind": "Cracked",
     "desc": "Practice · Survival · Events", "block": "grass"},
    {"name": "ExtremeCraft", "ip": "sl.extremecraft.net", "kind": "Cracked",
     "desc": "SkyBlock · Lifesteal · Towny", "block": "gold"},
    {"name": "Rempolon", "ip": "rempolon.eu", "kind": "Cracked",
     "desc": "Anarchy · Cross-play", "block": "dirt"},
    {"name": "Twenture", "ip": "sl.twenture.net", "kind": "Cracked",
     "desc": "Survival · Towny · PvP", "block": "emerald"},
    {"name": "Mineland", "ip": "msl.mineland.net", "kind": "Cracked",
     "desc": "Minigames network", "block": "diamond"},
]


def build(app, page):
    page.pack_propagate(False)
    page.grid_rowconfigure(3, weight=1)
    head = ctk.CTkFrame(page, fg_color="transparent")
    head.pack(fill="x", pady=(0, 12))
    ctk.CTkLabel(head, text="Servers", font=app.fonts["hero"], text_color=theme.TEXT,
                 anchor="w").pack(fill="x")
    ctk.CTkLabel(head, text="Popular premium and cracked servers, ready to join.",
                 font=app.fonts["body"], text_color=theme.MUTED, anchor="w").pack(fill="x")

    host = theme.card(page)
    host.pack(fill="x", pady=(0, 10))
    host_row = ctk.CTkFrame(host, fg_color="transparent")
    host_row.pack(fill="x", padx=16, pady=12)
    host_text = ctk.CTkFrame(host_row, fg_color="transparent")
    host_text.pack(side="left", fill="x", expand=True)
    ctk.CTkLabel(host_text, text="Host your own server", font=app.fonts["h2"],
                 text_color=theme.TEXT, anchor="w").pack(fill="x")
    ctk.CTkLabel(host_text, text="Mightycraft gives you a free Minecraft server with "
                 "DDoS protection and instant setup.", font=app.fonts["small"],
                 text_color=theme.MUTED, anchor="w").pack(fill="x")
    ctk.CTkButton(host_row, text="Open Mightycraft", height=34, corner_radius=9,
                  font=app.fonts["small"], fg_color=theme.RED,
                  hover_color=theme.RED_HOVER,
                  command=lambda: app.open_url(HOST_URL)).pack(side="right")

    current = tk.StringVar(value="All")
    ctk.CTkSegmentedButton(page, values=["All", "Premium", "Cracked"], variable=current,
                           height=32, font=app.fonts["small"], fg_color=theme.SURFACE,
                           selected_color=theme.CYAN_DIM, selected_hover_color=theme.CYAN,
                           unselected_color=theme.SURFACE,
                           unselected_hover_color=theme.SURFACE_2, text_color=theme.TEXT,
                           command=lambda value: _fill(app, listing, value)
                           ).pack(fill="x", pady=(0, 10))

    listing = ctk.CTkScrollableFrame(page, fg_color="transparent",
                                       scrollbar_button_color=theme.SURFACE_3,
                                       scrollbar_button_hover_color=theme.BORDER)
    listing.pack(fill="both", expand=True)
    _fill(app, listing, "All")


def _fill(app, listing, kind):
    for child in listing.winfo_children():
        child.destroy()
    rows = []
    for server in SERVERS:
        if kind != "All" and server["kind"] != kind:
            continue

        cracked = server["kind"] == "Cracked"
        accent = theme.RED if cracked else theme.CYAN
        accent_dim = theme.RED_DIM if cracked else theme.CYAN_DIM

        card = theme.card(listing, fg_color=theme.SURFACE_2,
                          border_color=accent_dim, border_width=1,
                          corner_radius=14)
        card.pack(fill="x", pady=5)

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=12)
        row.grid_columnconfigure(1, weight=1)

        # buttons  — packed FIRST (side=right must precede side=left in pack)
        btn_frame = ctk.CTkFrame(row, fg_color="transparent")
        btn_frame.pack(side="right", padx=(12, 0))
        ctk.CTkButton(btn_frame, text="Copy IP", width=84, height=30, corner_radius=8,
                      font=app.fonts["small"], fg_color=theme.SURFACE_3,
                      hover_color=theme.BORDER, text_color=theme.MUTED,
                      command=lambda a=server["ip"]: app.copy_ip(a)).pack(pady=(0, 6))
        ctk.CTkButton(btn_frame, text="Join", width=84, height=34,
                      corner_radius=8, font=app.fonts["small"],
                      fg_color=theme.RED, hover_color=theme.RED_HOVER,
                      text_color="white",
                      command=lambda a=server["ip"]: app.join_server(a)).pack()

        # block icon
        icon = tk.Canvas(row, width=38, height=42, bg=theme.SURFACE_2,
                         highlightthickness=0)
        theme.draw_cube(icon, 19, 6, 24, server["block"], seed=len(server["name"]))
        icon.pack(side="left", padx=(0, 14))

        # info block (expand to fill remaining space)
        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True)

        top = ctk.CTkFrame(info, fg_color="transparent")
        top.pack(fill="x")
        ctk.CTkLabel(top, text=server["name"], font=app.fonts["h2"],
                     text_color=theme.TEXT).pack(side="left")
        theme.badge(top, server["kind"].upper(), accent, accent_dim,
                    app.fonts["tiny"]).pack(side="left", padx=8)

        ctk.CTkLabel(info, text=server["desc"], font=app.fonts["small"],
                     text_color=theme.TEXT_SOFT, anchor="w").pack(fill="x", pady=(2, 0))
        ctk.CTkLabel(info, text=server["ip"], font=("Consolas", 11),
                     text_color=accent, anchor="w").pack(fill="x")

        status = ctk.CTkLabel(info, text="Checking\u2026", font=app.fonts["tiny"],
                              text_color=theme.MUTED, anchor="w")
        status.pack(fill="x")
        rows.append((server["ip"], status))

    ctk.CTkLabel(listing, text="IPs can change \u2014 if join fails check the server\u2019s site. Join needs 1.20+.",
                 font=app.fonts["tiny"], text_color=theme.MUTED).pack(pady=10)

    def ping_rows():
        _start_pings(app, rows)

    app.ping_servers = ping_rows
    if app.current_page == "servers":
        app.after(300, ping_rows)


def _start_pings(app, rows):
    for address, label in rows:
        cached = _STATUS_CACHE.get(address)
        if cached and time.time() - cached[0] < 60:
            _apply(app, label, cached[1])
            continue
        threading.Thread(target=_ping_worker, args=(app, address, label),
                         daemon=True).start()


def _ping_worker(app, address, label):
    try:
        result = server_ping.ping(address)
    except Exception:
        result = None
    _STATUS_CACHE[address] = (time.time(), result)
    app.ui(_apply, app, label, result)


def _apply(app, label, result):
    if not label.winfo_exists():
        return
    if result:
        label.configure(text=f"● {result['players']:,} / {result['max']:,} online · "
                             f"{result['latency']} ms · {result['version']}",
                        text_color=theme.BLUE)
    else:
        label.configure(text="● Offline or unreachable", text_color=theme.MUTED)
