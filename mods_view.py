"""Mods page: installed mods and a Modrinth content browser."""
import threading
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk

import mods
import theme

LOADERS = {"Fabric": "fabric", "Forge": "forge", "NeoForge": "neoforge", "Quilt": "quilt"}
TYPES = {"Mod": "mod", "Modpack": "modpack", "Resource Pack": "resourcepack",
         "Shader": "shader", "Data Pack": "datapack"}
SORTS = {"Downloads": "downloads", "Relevance": "relevance", "Newest": "newest"}
HINTS = {"datapack": "move it into your world's datapacks folder",
         "resourcepack": "enable it in Options → Resource Packs",
         "shader": "select it in Video Settings → Shaders"}


def build(app, page):
    head = ctk.CTkFrame(page, fg_color="transparent")
    head.pack(fill="x", pady=(0, 12))
    text = ctk.CTkFrame(head, fg_color="transparent")
    text.pack(side="left", fill="x", expand=True)
    ctk.CTkLabel(text, text="Mods", font=app.fonts["hero"], text_color=theme.TEXT,
                 anchor="w").pack(fill="x")
    ctk.CTkLabel(text, text="Manage installed mods or discover new content.",
                 font=app.fonts["body"], text_color=theme.MUTED, anchor="w").pack(fill="x")

    tab = tk.StringVar(value="Installed")
    tabs = ctk.CTkSegmentedButton(page, values=["Installed", "Browse"], variable=tab,
                                  height=34, font=app.fonts["body"],
                                  fg_color=theme.SURFACE, selected_color=theme.BLUE,
                                  selected_hover_color=theme.BLUE_HOVER,
                                  unselected_color=theme.SURFACE,
                                  unselected_hover_color=theme.SURFACE_2,
                                  text_color=theme.TEXT)
    tabs.pack(fill="x", pady=(0, 10))

    holder = ctk.CTkFrame(page, fg_color="transparent")
    holder.pack(fill="both", expand=True)
    holder.grid_rowconfigure(0, weight=1)
    holder.grid_columnconfigure(0, weight=1)
    frames = {}
    for name, builder in (("Installed", _installed), ("Browse", _browse)):
        frame = ctk.CTkFrame(holder, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="nsew")
        builder(app, frame)
        frames[name] = frame
    tabs.configure(command=lambda value: frames[value].tkraise())

    # exclusive VoxelSpire pack banner
    import voxel_features
    banner = theme.card(page, fg_color=theme.BLUE_DIM, border_color=theme.BLUE)
    row = ctk.CTkFrame(banner, fg_color="transparent")
    row.pack(fill="x", padx=14, pady=10)
    info = ctk.CTkFrame(row, fg_color="transparent")
    info.pack(side="left", fill="x", expand=True)
    ctk.CTkLabel(info, text="✦ VoxelSpire Exclusive Pack", font=app.fonts["h2"],
                 text_color=theme.TEXT, anchor="w").pack(fill="x")
    status = ctk.CTkLabel(info, text="", font=app.fonts["tiny"],
                          text_color=theme.BLUE_HOVER, anchor="w")
    status.pack(fill="x")

    def refresh_status():
        ready = sum(1 for _, ok in voxel_features.pack_status(app.instance_mods_dir())
                    if ok)
        status.configure(text=f"{ready}/{len(voxel_features.VOXEL_PACK)} installed · "
                         "FPS + VoxelSkins + dependency bundle")

    app.refresh_voxel_pack = refresh_status
    app.version_var.trace_add("write", lambda *_: refresh_status())
    theme.ghost_button(row, "Lite Shader",
                       command=app.install_lite_shader, width=96
                       ).pack(side="right", padx=6)
    theme.ghost_button(row, "One-click Setup",
                       command=app.one_click_setup, width=120
                       ).pack(side="right", padx=6)
    theme.primary_button(row, "Install pack",
                         command=lambda: app.install_voxel_pack(status)
                         ).pack(side="right")
    refresh_status()


# ---------------------------------------------------------------- installed
def _installed(app, frame):
    card = theme.card(frame)
    card.pack(fill="both", expand=True)

    title = ctk.CTkFrame(card, fg_color="transparent")
    title.pack(fill="x", padx=16, pady=(14, 4))
    ctk.CTkLabel(title, text="Installed mods", font=app.fonts["h2"],
                 text_color=theme.TEXT).pack(side="left")
    count = ctk.CTkLabel(title, text="0", font=app.fonts["small"], text_color=theme.MUTED)
    count.pack(side="left", padx=8)
    ctk.CTkButton(title, text="⚡ Boost FPS", height=30, corner_radius=8,
                  font=app.fonts["small"], fg_color=theme.BLUE,
                  hover_color=theme.BLUE_HOVER,
                  command=lambda: _boost(app, boost_status)).pack(side="right", padx=(0, 6))
    ctk.CTkButton(title, text="＋ Add from file", height=30, corner_radius=8,
                  font=app.fonts["small"], fg_color=theme.RED, hover_color=theme.RED_HOVER,
                  command=lambda: _add_files(app)).pack(side="right", padx=(0, 6))

    boost_status = ctk.CTkLabel(card, text="Tip: press F3 in game to see FPS. Boost installs "
                                "Sodium, Lithium, FerriteCore, Entity Culling and Fabric API.",
                                font=app.fonts["tiny"], text_color=theme.MUTED, anchor="w")
    boost_status.pack(fill="x", padx=16, pady=(0, 6))

    listing = ctk.CTkScrollableFrame(card, fg_color="transparent")
    listing.pack(fill="both", expand=True, padx=8, pady=(0, 12))

    def reload_mods():
        for child in listing.winfo_children():
            child.destroy()
        items = mods.list_mods(app.instance_mods_dir())
        count.configure(text=str(len(items)))
        if not items:
            ctk.CTkLabel(listing, text="No mods installed yet.\nUse “Add from file” or the "
                         "Browse tab →", font=app.fonts["small"],
                         text_color=theme.MUTED, justify="center").pack(pady=30)
            return
        for item in items:
            row = ctk.CTkFrame(listing, fg_color=theme.SURFACE_2, corner_radius=10)
            row.pack(fill="x", pady=3)
            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", fill="x", expand=True, padx=10, pady=6)
            name = item["name"] if len(item["name"]) <= 60 else item["name"][:57] + "…"
            ctk.CTkLabel(info, text=name, font=app.fonts["body"], text_color=theme.TEXT,
                         anchor="w").pack(fill="x")
            ctk.CTkLabel(info, text=f"{item['size'] / 1024:.0f} KB · "
                         f"{'enabled' if item['enabled'] else 'disabled'}",
                         font=app.fonts["tiny"], text_color=theme.MUTED,
                         anchor="w").pack(fill="x")
            ctk.CTkButton(row, text="✕", width=28, height=26, corner_radius=7,
                          fg_color="transparent", hover_color=theme.RED_DIM,
                          text_color=theme.MUTED,
                          command=lambda p=item["path"]: (mods.delete_mod(p), reload_mods())
                          ).pack(side="right", padx=(0, 8))
            switch = ctk.CTkSwitch(row, text="", width=38, progress_color=theme.BLUE,
                                   button_color=theme.TEXT, fg_color=theme.SURFACE,
                                   command=lambda p=item["path"]: (
                                       mods.toggle_mod(p), reload_mods()))
            switch.pack(side="right", padx=6)
            if item["enabled"]:
                switch.select()

    app.reload_mods = reload_mods
    app.version_var.trace_add("write", lambda *_: reload_mods())
    reload_mods()


# ---------------------------------------------------------------- browser
def _browse(app, frame):
    toolbar = theme.card(frame)
    toolbar.pack(fill="x", pady=(0, 8))

    search_row = ctk.CTkFrame(toolbar, fg_color="transparent")
    search_row.pack(fill="x", padx=12, pady=(10, 4))
    entry = ctk.CTkEntry(search_row, placeholder_text="Search content…", height=32,
                        font=app.fonts["body"], fg_color=theme.SURFACE_2,
                        border_color=theme.BORDER, text_color=theme.TEXT)
    entry.pack(side="left", fill="x", expand=True)

    filters = ctk.CTkFrame(toolbar, fg_color="transparent")
    filters.pack(fill="x", padx=12, pady=(2, 10))
    type_menu = ctk.CTkOptionMenu(filters, values=list(TYPES), height=28, width=120,
                                 font=app.fonts["small"], fg_color=theme.SURFACE_2,
                                 button_color=theme.SURFACE_2, button_hover_color=theme.BORDER,
                                 dropdown_fg_color=theme.SURFACE,
                                 dropdown_hover_color=theme.BLUE_DIM, text_color=theme.TEXT)
    type_menu.pack(side="left")
    loader_menu = ctk.CTkOptionMenu(filters, values=list(LOADERS), height=28, width=110,
                                   font=app.fonts["small"], fg_color=theme.SURFACE_2,
                                   button_color=theme.SURFACE_2,
                                   button_hover_color=theme.BORDER,
                                   dropdown_fg_color=theme.SURFACE,
                                   dropdown_hover_color=theme.BLUE_DIM,
                                   text_color=theme.TEXT)
    loader_menu.pack(side="left", padx=6)
    sort_menu = ctk.CTkOptionMenu(filters, values=list(SORTS), height=28, width=110,
                                 font=app.fonts["small"], fg_color=theme.SURFACE_2,
                                 button_color=theme.SURFACE_2, button_hover_color=theme.BORDER,
                                 dropdown_fg_color=theme.SURFACE,
                                 dropdown_hover_color=theme.BLUE_DIM, text_color=theme.TEXT)
    sort_menu.pack(side="left")
    ctk.CTkButton(filters, text="Search", width=70, height=28, corner_radius=8,
                  font=app.fonts["small"], fg_color=theme.BLUE, hover_color=theme.BLUE_HOVER,
                  command=lambda: _search(app, entry, type_menu, loader_menu, sort_menu,
                                          results, status)).pack(side="right")
    entry.bind("<Return>", lambda _e: _search(app, entry, type_menu, loader_menu,
                                             sort_menu, results, status))

    status = ctk.CTkLabel(frame, text="Search Modrinth to install mods, packs and shaders.",
                         font=app.fonts["small"], text_color=theme.MUTED, anchor="w")
    status.pack(fill="x", pady=(0, 4))
    results = ctk.CTkScrollableFrame(frame, fg_color="transparent")
    results.pack(fill="both", expand=True)


def _add_files(app):
    paths = filedialog.askopenfilenames(
        filetypes=[("Mod files", "*.jar"), ("All files", "*.*")])
    if not paths:
        return
    added = mods.add_files(paths, app.instance_mods_dir())
    app.toast(f"Added {len(added)} mod file(s).")
    app.reload_mods()


def _boost(app, status):
    if "fabric" not in app.version_var.get().lower():
        app.toast("Boost needs a Fabric instance - create one from Versions → New instance.")
        return
    mc = mods.mc_version_from(app.version_var.get())
    game_dir = app.game_dir_var.get()
    instance = app.instance_mods_dir()
    status.configure(text="Installing performance mods…")

    def work():
        installed, failed = mods.install_optimization_pack(
            mc, "fabric", game_dir, app.progress,
            log=lambda m: app.ui(app.log, m), mods_target=instance)
        app.ui(app.reload_mods)
        app.ui(status.configure, {"text": f"Installed {len(installed)} performance mods"
                                          + (f" · {len(failed)} skipped" if failed else "")})
        app.ui(app.toast, f"⚡ Installed {len(installed)} FPS mods"
               + (f", skipped {len(failed)}" if failed else ""))

    threading.Thread(target=work, daemon=True).start()


def _search(app, entry, type_menu, loader_menu, sort_menu, results, status):
    query = entry.get().strip()
    if not query:
        app.toast("Type something to search.")
        return
    mc = mods.mc_version_from(app.version_var.get())
    kind = TYPES.get(type_menu.get(), "mod")
    loader = LOADERS.get(loader_menu.get(), "fabric")
    index = SORTS.get(sort_menu.get(), "relevance")
    status.configure(text=f"Searching “{query}” · {kind} · {mc} · {loader}…")

    def work():
        try:
            hits = mods.search_mods(query, mc, loader, project_type=kind, index=index)
        except Exception as exc:
            app.ui(status.configure, {"text": f"Search failed: {exc}"})
            return
        app.ui(_show_hits, app, hits, results, status, mc, loader, kind)

    threading.Thread(target=work, daemon=True).start()


def _show_hits(app, hits, results, status, mc, loader, kind):
    for child in results.winfo_children():
        child.destroy()
    if not hits:
        status.configure(text="Nothing found for these filters.")
        return
    status.configure(text=f"{len(hits)} result(s) · {kind} · {mc} · {loader}")
    for hit in hits:
        card = theme.card(results)
        card.pack(fill="x", pady=4)
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=9)
        tile = ctk.CTkLabel(row, text=hit.get("title", "?")[:1].upper(), width=38,
                           height=38, corner_radius=9, fg_color=theme.BLUE_DIM,
                           text_color=theme.BLUE_HOVER, font=app.fonts["h2"])
        tile.pack(side="left")
        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True, padx=10)
        title = hit.get("title", "?")
        if len(title) > 48:
            title = title[:45] + "…"
        ctk.CTkLabel(info, text=title, font=app.fonts["body"], text_color=theme.TEXT,
                     anchor="w").pack(fill="x")
        desc = hit.get("description", "")
        if len(desc) > 90:
            desc = desc[:87] + "…"
        ctk.CTkLabel(info, text=desc, font=app.fonts["tiny"], text_color=theme.MUTED,
                     anchor="w").pack(fill="x")
        ctk.CTkLabel(info, text=f"{hit.get('downloads', 0):,} downloads · "
                     f"{hit.get('author', '?')}", font=app.fonts["tiny"],
                     text_color=theme.MUTED, anchor="w").pack(fill="x")
        ctk.CTkButton(row, text="Install", width=64, height=28, corner_radius=8,
                      font=app.fonts["small"], fg_color=theme.RED,
                      hover_color=theme.RED_HOVER,
                      command=lambda h=hit: _install(app, h, status, mc, loader, kind)
                      ).pack(side="right")


def _install(app, hit, status, mc, loader, kind):
    if kind == "modpack":
        app.toast("Modpack installation is coming in a later update.")
        return
    game_dir = app.game_dir_var.get()
    instance = app.instance_mods_dir()
    status.configure(text=f"Installing {hit.get('title', 'content')}…")

    def work():
        try:
            path = mods.install_modrinth(hit["project_id"], mc, loader, game_dir,
                                        app.progress, kind, mods_target=instance)
            app.ui(app.reload_mods)
            if hasattr(app, "refresh_voxel_pack"):
                app.ui(app.refresh_voxel_pack)
            app.ui(status.configure, {"text": f"Installed {path.name}"})
            hint = HINTS.get(kind)
            app.ui(app.toast, f"Installed {path.name}" + (f" - {hint}" if hint else ""))
        except Exception as exc:
            app.ui(status.configure, {"text": f"Install failed: {exc}"})

    threading.Thread(target=work, daemon=True).start()
