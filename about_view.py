"""About page: version, links and ways to send feedback."""
import platform
import sys

import customtkinter as ctk

import servers_view
import theme

VERSION = "2.2"


def build(app, page):
    head = ctk.CTkFrame(page, fg_color="transparent")
    head.pack(fill="x", pady=(0, 14))
    ctk.CTkLabel(head, text="About", font=app.fonts["hero"], text_color=theme.TEXT,
                 anchor="w").pack(fill="x")
    ctk.CTkLabel(head, text="Who we are and how to reach us.", font=app.fonts["body"],
                 text_color=theme.MUTED, anchor="w").pack(fill="x")

    # brand
    brand = theme.card(page)
    brand.pack(fill="x", pady=(0, 10))
    row = ctk.CTkFrame(brand, fg_color="transparent")
    row.pack(fill="x", padx=16, pady=14)
    ctk.CTkLabel(row, text="", image=theme.logo((56, 56)), fg_color="transparent"
                 ).pack(side="left")
    text = ctk.CTkFrame(row, fg_color="transparent")
    text.pack(side="left", padx=14)
    ctk.CTkLabel(text, text="VoxelSpire Launcher", font=app.fonts["h1"],
                 text_color=theme.TEXT, anchor="w").pack(fill="x")
    ctk.CTkLabel(text, text=f"Version {VERSION} · Minecraft Java launcher",
                 font=app.fonts["small"], text_color=theme.MUTED,
                 anchor="w").pack(fill="x")

    # exclusive features
    exclusive = theme.card(page)
    exclusive.pack(fill="x", pady=(0, 10))
    ex_row = ctk.CTkFrame(exclusive, fg_color="transparent")
    ex_row.pack(fill="x", padx=16, pady=14)
    text = ctk.CTkFrame(ex_row, fg_color="transparent")
    text.pack(side="left", fill="x", expand=True)
    ctk.CTkLabel(text, text="✦ VoxelSpire Exclusive", font=app.fonts["h2"],
                 text_color=theme.TEXT, anchor="w").pack(fill="x")
    ctk.CTkLabel(text, text="One-click setup: your skin, cape, FPS pack and "
                 "VoxelSkins server in one go.", font=app.fonts["small"],
                 text_color=theme.MUTED, anchor="w").pack(fill="x")
    theme.primary_button(ex_row, "Run Setup", command=app.one_click_setup,
                         width=110).pack(side="right")

    # feedback - the reason this page exists
    feedback = theme.card(page)
    feedback.pack(fill="x", pady=(0, 10))
    title = ctk.CTkFrame(feedback, fg_color="transparent")
    title.pack(fill="x", padx=16, pady=(14, 0))
    ctk.CTkLabel(title, text="Help us improve", font=app.fonts["h2"],
                 text_color=theme.TEXT).pack(side="left")
    ctk.CTkLabel(feedback, text="Found a bug or have an idea? Tell us on Discord - we read "
                 "everything. Include your log so we can fix it faster.",
                 font=app.fonts["body"], text_color=theme.MUTED, anchor="w",
                 justify="left", wraplength=760).pack(fill="x", padx=16, pady=(6, 10))
    box = ctk.CTkTextbox(feedback, height=90, corner_radius=10, border_width=1,
                         border_color=theme.BORDER, fg_color=theme.SURFACE_2,
                         text_color=theme.TEXT, font=app.fonts["body"])
    box.pack(fill="x", padx=16, pady=(0, 8))
    send_row = ctk.CTkFrame(feedback, fg_color="transparent")
    send_row.pack(fill="x", padx=16, pady=(0, 10))
    status = ctk.CTkLabel(send_row, text="", font=app.fonts["tiny"],
                          text_color=theme.MUTED, anchor="w")
    status.pack(side="left")
    ctk.CTkButton(send_row, text=f"{theme.icon('send')}  Send feedback", width=150,
                  height=32, corner_radius=9, font=app.fonts["small"],
                  fg_color=theme.BLUE, hover_color=theme.BLUE_HOVER,
                  command=lambda: app.send_feedback(box.get("1.0", "end"), status)
                  ).pack(side="right")
    buttons = ctk.CTkFrame(feedback, fg_color="transparent")
    buttons.pack(fill="x", padx=16, pady=(0, 10))
    ctk.CTkButton(buttons, text="Join Discord", height=34,
                  corner_radius=10, font=app.fonts["small"], fg_color=theme.BLUE,
                  hover_color=theme.BLUE_HOVER, command=app.open_discord
                  ).pack(side="left", padx=(0, 6))
    ctk.CTkButton(buttons, text="YouTube", height=34,
                  corner_radius=10, font=app.fonts["small"], fg_color=theme.RED_DIM,
                  hover_color=theme.RED, text_color=theme.RED_HOVER,
                  command=app.open_youtube).pack(side="left", padx=(0, 6))
    ctk.CTkButton(buttons, text="Copy diagnostics", height=34,
                  corner_radius=10, font=app.fonts["small"], fg_color=theme.SURFACE_2,
                  hover_color=theme.BORDER, text_color=theme.TEXT,
                  command=app.copy_diagnostics).pack(side="left")
    ctk.CTkLabel(feedback, text="Copy diagnostics puts your version, OS, Java path and log "
                 "location on the clipboard - paste it with your message.",
                 font=app.fonts["tiny"], text_color=theme.MUTED, anchor="w"
                 ).pack(fill="x", padx=16, pady=(0, 14))

    # links
    links = theme.card(page)
    links.pack(fill="x", pady=(0, 10))
    ctk.CTkLabel(links, text="Links", font=app.fonts["h2"], text_color=theme.TEXT,
                 anchor="w").pack(fill="x", padx=16, pady=(14, 6))
    for label, value, command in (
            ("Server hosting", "Mightycraft - free Minecraft server hosting",
             lambda: app.open_url(servers_view.HOST_URL)),
            ("Discord", app.discord_var.get(), app.open_discord),
            ("YouTube", app.youtube_var.get(), app.open_youtube)):
        row = ctk.CTkFrame(links, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=3)
        ctk.CTkLabel(row, text=label, font=app.fonts["small"], width=110,
                     text_color=theme.MUTED, anchor="w").pack(side="left")
        ctk.CTkLabel(row, text=value, font=app.fonts["small"], text_color=theme.TEXT,
                     anchor="w").pack(side="left", fill="x", expand=True)
        ctk.CTkButton(row, text="↗", width=30, height=24,
                      corner_radius=7, font=app.fonts["tiny"], fg_color=theme.SURFACE_2,
                      hover_color=theme.BLUE_DIM, text_color=theme.BLUE_HOVER,
                      command=command).pack(side="right")
    ctk.CTkFrame(links, fg_color="transparent", height=8).pack()

    # environment
    env = theme.card(page)
    env.pack(fill="x")
    ctk.CTkLabel(env, text="This PC", font=app.fonts["h2"], text_color=theme.TEXT,
                 anchor="w").pack(fill="x", padx=16, pady=(14, 4))
    detail = (f"{platform.system()} {platform.release()} ({platform.machine()}) · "
              f"Python {sys.version.split()[0]} · Java: "
              f"{app.java_var.get() or 'not set'}")
    ctk.CTkLabel(env, text=detail, font=app.fonts["tiny"], text_color=theme.MUTED,
                 anchor="w", justify="left", wraplength=760).pack(fill="x", padx=16,
                                                                 pady=(0, 14))
