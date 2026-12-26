"""VoxelSpire Launcher - main window and launch engine wiring."""
import json
import queue
import re
import sys
import threading
import time
import tkinter as tk
import urllib.request
import webbrowser
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

import about_view
import auth
import core
import crash_dialog
import dashboard
import diagnostics
import dialogs
import instance_dialog
import java
import library
import login_dialog
import mods
import mods_view
import voxel_features
import server_ping
import servers_view
import settings_view
import skins
import theme

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
CONFIG = HERE / "config.json"
ACCOUNT = HERE / "account.json"

NAV_LABELS = {"dashboard": "Home", "versions": "Versions", "servers": "Servers",
              "mods": "Mods", "skins": "Skins", "settings": "Settings",
              "about": "About"}
NAV_ORDER = ["dashboard", "versions", "servers", "mods", "skins",
             "settings", "about"]
TOAST_COLORS = {
    "info": (theme.BLUE_HOVER, theme.BLUE_DIM),
    "ok": (theme.GREEN, theme.GREEN_DIM),
    "warn": (theme.AMBER, theme.AMBER_DIM),
    "error": (theme.RED_HOVER, theme.RED_DIM),
}


def _enable_dpi_awareness():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError):
            pass


_enable_dpi_awareness()


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("VoxelSpire Launcher")
        try:
            self.iconbitmap(str(HERE / "icon.ico"))
        except tk.TclError:
            pass
        self.geometry("1280x800")
        self.minsize(1040, 660)
        self.configure(fg_color=theme.BG)

        self.fonts = theme.fonts()
        self.data_dir = DATA
        self.mods_root = DATA / "mods"
        self.log_file = DATA / "logs" / time.strftime("launcher-%Y%m%d-%H%M%S.log")
        self.cfg = self._load_config()
        geometry = self.cfg.get("geometry") or ""
        match = re.match(r"(\d+)x(\d+)([+-]\d+)([+-]\d+)", geometry)
        if match:
            width, height, x, y = (int(value) for value in match.groups())
            if x < 0 or y < 0:
                x, y = max(x, 30), max(y, 30)
            try:
                self.geometry(f"{width}x{height}+{x}+{y}")
            except tk.TclError:
                pass
        elif geometry:
            try:
                self.geometry(geometry)
            except tk.TclError:
                pass
        self.account = auth.load_account(ACCOUNT)
        self.versions = {}
        self.all_versions = {}
        self.local_profiles = self._scan_local()
        self.busy = False
        self.process = None
        self.log_window = None
        self.log_text = None
        self.login_window = None
        self.instance_window = None
        self._versions_loading = False
        self._ui_queue = queue.Queue()
        self._prog = (0, 1)
        self._prog_lock = threading.Lock()
        self._toast_job = None

        self.account_var = tk.StringVar(
            value=self.account["name"] if self.account else self.cfg["player"])
        self.account_type_var = tk.StringVar(
            value="Microsoft" if self.account and self.account.get("user_type") == "msa"
            else "Offline")
        self.version_var = tk.StringVar(value=self.cfg["version"])
        self.play_status_var = tk.StringVar(value="Ready")
        self.progress_var = tk.StringVar(value="")
        self.ram_var = tk.DoubleVar(value=self.cfg["ram"])
        self.game_dir_var = tk.StringVar(value=self.cfg["game_dir"])
        self.java_var = tk.StringVar(value=self.cfg["java"])
        self.snap_var = tk.BooleanVar(value=self.cfg["snapshots"])
        self.keep_open_var = tk.BooleanVar(value=self.cfg["keep_open"])
        self.toast_var = tk.StringVar()
        self.discord_var = tk.StringVar(value=self.cfg["discord"])
        self.youtube_var = tk.StringVar(value=self.cfg["youtube"])
        self.webhook_var = tk.StringVar(value=self.cfg["feedback_webhook"])
        self.skin_server_var = tk.StringVar(value=self.cfg["skin_server"])

        self.pages = {}
        self.nav_buttons = {}
        self.nav_icons = {}
        self.nav_bars = {}
        self.toast_stack = []
        self.current_page = "dashboard"
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, minsize=200)
        self.grid_columnconfigure(1, weight=1)
        mods.migrate_shared_mods(self.mods_root, self.version_var.get(),
                                 self.game_dir_var.get())
        voxel_features.enable_exclusive(self)
        self._build_sidebar()
        self._build_content()
        self.show_page("dashboard")
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<Control-Return>", lambda _e: self.on_play())
        self.bind("<F5>", lambda _e: self.reload_versions(force=True))
        for index, key in enumerate(NAV_ORDER, start=1):
            self.bind(f"<Control-{index}>", lambda _e, k=key: self.show_page(k))
        self.after(40, self._drain_ui)
        self.after(150, self._tick_progress)
        self.after(800, self.reload_versions)

    # ------------------------------------------------------------ config
    def _load_config(self):
        defaults = {"ram": 4096, "game_dir": str(DATA / "game"), "java": "",
                    "snapshots": False, "keep_open": True, "player": "Player",
                    "version": "", "geometry": "",
                    "discord": "https://discord.gg/z6NbNNf59B",
                    "youtube": "https://www.youtube.com/@MightMess",
                    "feedback_webhook": "", "skin_server": "", "playtime": {}}
        try:
            defaults.update(json.loads(CONFIG.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
        return defaults

    def _write_config(self):
        data = {"ram": int(self.ram_var.get()), "game_dir": self.game_dir_var.get(),
                "java": self.java_var.get(), "snapshots": bool(self.snap_var.get()),
                "keep_open": bool(self.keep_open_var.get()),
                "player": self.account_var.get(), "version": self.version_var.get(),
                "geometry": self.geometry(), "discord": self.discord_var.get(),
                "youtube": self.youtube_var.get(),
                "feedback_webhook": self.webhook_var.get(),
                "skin_server": self.skin_server_var.get(),
                "playtime": self.cfg.get("playtime", {})}
        CONFIG.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def save_settings(self):
        self._write_config()
        self.saved_label.configure(text="Saved ✓")
        self.after(2200, lambda: self.saved_label.configure(text=""))
        self.toast("Settings saved.")

    def _add_playtime(self, seconds):
        if seconds <= 0:
            return
        day = time.strftime("%Y-%m-%d")
        stats = self.cfg.setdefault("playtime", {})
        stats[day] = stats.get(day, 0) + seconds
        self._write_config()
        if hasattr(self, "refresh_playtime"):
            self.refresh_playtime()

    def _on_close(self):
        self._write_config()
        if self.process and self.process.poll() is None:
            if not self.ask_yes_no("Quit", "Minecraft is running. Close the launcher anyway?"):
                return
        server_ping.close_all()
        self.destroy()

    # ------------------------------------------------------------ layout
    def _build_sidebar(self):
        side = ctk.CTkFrame(self, fg_color=theme.SIDEBAR, corner_radius=0, width=200)
        side.grid(row=0, column=0, sticky="ns")
        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)

        brand = ctk.CTkFrame(side, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=16, pady=(20, 14))
        ctk.CTkLabel(brand, text="", image=theme.logo((30, 30)),
                     fg_color="transparent").pack(side="left")
        txt = ctk.CTkFrame(brand, fg_color="transparent")
        txt.pack(side="left", padx=(10, 0))
        ctk.CTkLabel(txt, text="VoxelSpire", font=self.fonts["h2"],
                     text_color=theme.CYAN, anchor="w").pack(fill="x")
        ctk.CTkLabel(txt, text=f"v{about_view.VERSION}", font=self.fonts["tiny"],
                     text_color=theme.MUTED, anchor="w").pack(fill="x")

        ctk.CTkFrame(side, height=1, fg_color=theme.BORDER).grid(
            row=1, column=0, sticky="ew", padx=16, pady=(0, 8))

        nav_groups = [
            [("dashboard", "home", "Home"),
             ("versions", "games", "Versions"),
             ("servers", "servers", "Servers")],
            [("mods", "mods", "Mods"),
             ("skins", "skins", "Skins")],
        ]
        row = 2
        for group in nav_groups:
            for key, glyph, label in group:
                self._nav_button(side, row, key, glyph, label)
                row += 1
            ctk.CTkFrame(side, height=1, fg_color=theme.BORDER).grid(
                row=row, column=0, sticky="ew", padx=16, pady=5)
            row += 1

        add_btn = ctk.CTkButton(
            side, text="+ New Instance", height=36, corner_radius=10,
            font=self.fonts["small"], fg_color=theme.SURFACE_2,
            hover_color=theme.CYAN_DIM, text_color=theme.MUTED,
            border_width=1, border_color=theme.BORDER,
            command=self.open_instance_dialog)
        add_btn.grid(row=row, column=0, padx=14, pady=4, sticky="ew")
        row += 1

        side.grid_rowconfigure(row, weight=1)
        row += 1

        for key, glyph, label in (("settings", "settings", "Settings"),
                                   ("about", "info", "About")):
            self._nav_button(side, row, key, glyph, label)
            row += 1

    def _nav_button(self, parent, row, key, icon_name, label=""):
        holder = ctk.CTkFrame(parent, fg_color="transparent", height=42)
        holder.grid(row=row, column=0, sticky="ew", padx=8, pady=1)
        holder.grid_propagate(False)
        holder.grid_columnconfigure(0, weight=1)

        bar = ctk.CTkFrame(holder, width=3, height=28, corner_radius=2,
                           fg_color="transparent")
        bar.place(x=0, rely=0.5, anchor="w")

        btn = ctk.CTkButton(
            holder, text=f"  {label}", image=theme.icon_image(icon_name, (18, 18)),
            compound="left", anchor="w", width=180, height=38, corner_radius=10,
            font=self.fonts["small"], fg_color="transparent",
            hover_color=theme.SURFACE_2, text_color=theme.MUTED,
            command=lambda k=key: self.show_page(k))
        btn.grid(row=0, column=0, sticky="ew", padx=(4, 0))
        btn.bind("<Enter>", lambda _e, k=key: self._hover_nav(k, True))
        btn.bind("<Leave>", lambda _e, k=key: self._hover_nav(k, False))

        self.nav_buttons[key] = btn
        self.nav_bars[key] = bar
        self.nav_icons[key] = icon_name

    def _hover_nav(self, key, inside):
        if key == self.current_page:
            return
        btn = self.nav_buttons.get(key)
        if btn is None:
            return
        btn.configure(
            text_color=theme.CYAN_HOVER if inside else theme.MUTED,
            image=theme.icon_image(self.nav_icons[key], (18, 18),
                                   theme.CYAN_HOVER if inside else theme.MUTED))

    def _separator(self, parent, row):
        ctk.CTkFrame(parent, height=1, fg_color=theme.BORDER
                     ).grid(row=row, column=0, sticky="ew", padx=16, pady=5)

    def _build_content(self):
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=0, column=1, sticky="nsew", padx=(20, 22), pady=(18, 6))
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=1)
        self._content = content

        self.toast_box = ctk.CTkFrame(content, fg_color="transparent")
        self.toast_box.grid(row=2, column=0, sticky="ew")

        # ad banner — always visible at the bottom of every page
        self._build_ad_banner(content)

        self._builders = {
            "dashboard": dashboard.build, "versions": library.versions,
            "servers": servers_view.build, "mods": mods_view.build,
            "skins": library.skins, "settings": settings_view.build,
            "about": about_view.build,
        }
        self._built = set()
        self._ensure_page("dashboard")

    def _build_ad_banner(self, parent):
        """Rotating ad banner shown at the bottom of every page."""
        ADS = [
            {
                "title": "Host Your Own Server Free",
                "body": "Mightycraft — instant setup, DDoS protection, no credit card.",
                "cta": "Get Free Server",
                "url_attr": "discord_var",
                "url_override": "https://mightycraft.ahmfar32.workers.dev/",
                "color": theme.CYAN,
                "dim": theme.CYAN_DIM,
                "block": "emerald",
            },
            {
                "title": "Join the VoxelSpire Discord",
                "body": "Chat with the community, get support and share your builds.",
                "cta": "Join Discord",
                "url_attr": "discord_var",
                "url_override": None,
                "color": theme.BLUE,
                "dim": theme.BLUE_DIM,
                "block": "diamond",
            },
            {
                "title": "Watch on YouTube",
                "body": "Tutorials, mod reviews and Minecraft news by MightMess.",
                "cta": "Watch Now",
                "url_attr": "youtube_var",
                "url_override": None,
                "color": theme.RED,
                "dim": theme.RED_DIM,
                "block": "redstone",
            },
        ]

        banner = ctk.CTkFrame(parent, fg_color=theme.SURFACE_2,
                              corner_radius=0, height=52)
        banner.grid(row=3, column=0, sticky="ew", pady=(4, 6))
        banner.grid_propagate(False)
        banner.grid_columnconfigure(1, weight=1)

        # left colored stripe
        stripe = ctk.CTkFrame(banner, width=5, corner_radius=0,
                              fg_color=theme.CYAN)
        stripe.grid(row=0, column=0, sticky="ns")

        # block icon
        import tkinter as tk
        icon_canvas = tk.Canvas(banner, width=34, height=36,
                                bg=theme.SURFACE_2, highlightthickness=0)
        icon_canvas.grid(row=0, column=1, padx=(12, 8), sticky="w")

        text_frame = ctk.CTkFrame(banner, fg_color="transparent")
        text_frame.grid(row=0, column=2, sticky="ew")
        parent.grid_columnconfigure(2, weight=1)

        title_lbl = ctk.CTkLabel(text_frame, text="", font=self.fonts["small"],
                                 text_color=theme.TEXT, anchor="w")
        title_lbl.pack(fill="x")
        body_lbl = ctk.CTkLabel(text_frame, text="", font=self.fonts["tiny"],
                                text_color=theme.MUTED, anchor="w")
        body_lbl.pack(fill="x")

        cta_btn = ctk.CTkButton(banner, text="", width=120, height=32,
                                corner_radius=8, font=self.fonts["small"],
                                fg_color=theme.CYAN_DIM, hover_color=theme.CYAN,
                                text_color=theme.CYAN)
        cta_btn.grid(row=0, column=3, padx=(8, 16), sticky="e")

        # close / dismiss dot
        ctk.CTkLabel(banner, text="\u00d7", font=self.fonts["body"],
                     text_color=theme.MUTED, cursor="hand2",
                     fg_color="transparent").grid(row=0, column=4, padx=(0, 10))

        state = {"idx": 0}

        def rotate():
            ad = ADS[state["idx"] % len(ADS)]
            stripe.configure(fg_color=ad["color"])
            icon_canvas.delete("all")
            theme.draw_cube(icon_canvas, 17, 7, 20, ad["block"],
                            seed=state["idx"])
            title_lbl.configure(text=ad["title"], text_color=ad["color"])
            body_lbl.configure(text=ad["body"])
            cta_btn.configure(text=ad["cta"],
                              fg_color=ad["dim"], hover_color=ad["color"],
                              text_color=ad["color"],
                              command=lambda url=(ad["url_override"] or
                                                  getattr(self, ad["url_attr"]).get()):
                                       self.open_url(url))
            state["idx"] += 1
            self.after(5000, rotate)

        rotate()
        self._ad_banner = banner

    def _ensure_page(self, name):
        """Build a page the first time it is opened (fast startup)."""
        if name in self._built:
            return
        page = ctk.CTkFrame(self._content, fg_color="transparent")
        page.grid(row=0, column=0, sticky="nsew")
        self._builders[name](self, page)
        self.pages[name] = page
        self._built.add(name)

    def show_page(self, name):
        self._ensure_page(name)
        self.current_page = name
        self.pages[name].tkraise()
        if name == "servers" and hasattr(self, "ping_servers"):
            self.ping_servers()
        for key, btn in self.nav_buttons.items():
            active = key == name
            btn.configure(
                fg_color=theme.CYAN_DIM if active else "transparent",
                text_color=theme.CYAN if active else theme.MUTED,
                image=theme.icon_image(self.nav_icons[key], (18, 18),
                                       theme.CYAN if active else theme.MUTED))
            self.nav_bars[key].configure(fg_color=theme.CYAN if active
                                         else "transparent")

    # ------------------------------------------------------------ ui thread
    def ui(self, fn, *args):
        """Run fn on the Tk thread (safe from workers)."""
        self._ui_queue.put((fn, args))

    def _drain_ui(self):
        try:
            while True:
                fn, args = self._ui_queue.get_nowait()
                fn(*args)
        except queue.Empty:
            pass
        self.after(40, self._drain_ui)

    def toast(self, text, kind="info"):
        """Show up to 3 toasts stacked at the bottom with a status color."""
        color, bg = TOAST_COLORS.get(kind, TOAST_COLORS["info"])
        item = ctk.CTkLabel(self.toast_box, text=str(text), font=self.fonts["small"],
                            text_color=color, fg_color=bg,
                            corner_radius=theme.RADIUS_CHIP, anchor="w", padx=10)
        item.pack(fill="x", pady=2)
        self.toast_stack.append(item)
        while len(self.toast_stack) > 3:
            stale = self.toast_stack.pop(0)
            try:
                stale.destroy()
            except tk.TclError:
                pass
        delay = 6000 if kind == "error" else 3500
        self.after(delay, lambda widget=item: self._dismiss_toast(widget))

    def _dismiss_toast(self, widget):
        if widget in self.toast_stack:
            self.toast_stack.remove(widget)
        try:
            widget.destroy()
        except tk.TclError:
            pass

    def show_error(self, message, traceback_text=""):
        """Friendly error toast plus a Copy details button for the traceback."""
        self.toast(message, "error")
        if traceback_text:
            win = ctk.CTkToplevel(self)
            win.title("Details")
            win.geometry(f"560x300+{self.winfo_rootx() + 220}+{self.winfo_rooty() + 160}")
            win.configure(fg_color=theme.SURFACE)
            win.transient(self)
            box = ctk.CTkTextbox(win, fg_color=theme.CONSOLE_BG,
                                text_color=theme.TEXT_SOFT, font=theme.fonts()["mono"])
            box.pack(fill="both", expand=True, padx=14, pady=(14, 6))
            box.insert("1.0", traceback_text)
            box.configure(state="disabled")
            theme.secondary_button(
                win, "Copy details",
                command=lambda: (self.clipboard_clear(),
                                 self.clipboard_append(traceback_text),
                                 self.toast("Details copied", "ok"))).pack(pady=(0, 14))

    def ask_yes_no(self, title, message):
        return dialogs.confirm_dialog(self, title, message, "Confirm", danger=True)

    # ------------------------------------------------------------ progress
    def progress(self, done, total):
        with self._prog_lock:
            self._prog = (done, max(total, 1))

    def _reset_progress(self):
        with self._prog_lock:
            self._prog = (0, 1)

    def _tick_progress(self):
        with self._prog_lock:
            done, total = self._prog
        if hasattr(self, "progress_bar"):
            ratio = min(1.0, done / total) if total else 0
            self.progress_bar.set(ratio)
            color = theme.BLUE
            if getattr(self, "_progress_done", False):
                color = theme.GREEN
            elif getattr(self, "_progress_failed", False):
                color = theme.RED
            self.progress_bar.configure(progress_color=color)
            self.progress_var.set(f"{round(ratio * 100)}%" if ratio else "")
        self.after(150, self._tick_progress)

    def _signal_progress(self, ok):
        self._progress_done = ok
        self._progress_failed = not ok
        self.after(1200, lambda: setattr(self, "_progress_done", False))

    def set_busy(self, busy):
        self.busy = busy
        if hasattr(self, "play_btn"):
            self.play_btn.configure(state="disabled" if busy else "normal")
        self.play_status_var.set("Working…" if busy else "Ready")

    # ------------------------------------------------------------ versions
    def _scan_local(self):
        profiles = {}
        vdir = DATA / "versions"
        if vdir.is_dir():
            for file in vdir.glob("*/*.json"):
                try:
                    data = json.loads(file.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                profiles[data["id"]] = {"id": data["id"],
                                        "type": data.get("type", "custom"), "url": None}
        return profiles

    def reload_versions(self, force=False):
        if self._versions_loading:
            return
        self._versions_loading = True
        snapshots = bool(self.snap_var.get())
        threading.Thread(target=self._versions_worker, args=(snapshots, force),
                         daemon=True).start()

    def _versions_worker(self, snapshots, force=False):
        try:
            manifest = core.fetch_version_manifest(DATA / "version_manifest.json",
                                                   force=force)
        except Exception as exc:
            self.ui(self.toast, f"Could not load versions: {exc}")
            return
        finally:
            self._versions_loading = False
        entries = {v["id"]: v for v in manifest["versions"]
                   if snapshots or v["type"] == "release"}
        all_entries = {v["id"]: v for v in manifest["versions"]}
        self.ui(self._apply_versions, entries, all_entries, manifest["latest"])

    def version_options(self):
        ids = list(self.versions)
        for vid in self.local_profiles:
            if vid not in ids:
                ids.insert(0, vid)
        return ids[:80] or ["Loading…"]

    def _apply_versions(self, entries, all_entries, latest):
        self.versions = entries
        self.all_versions = all_entries
        options = self.version_options()
        if options == ["Loading…"]:
            return
        if self.version_var.get() not in options:
            preferred = latest.get("release")
            self.version_var.set(preferred if preferred in options else options[0])
        self.version_menu.configure(values=options)
        if hasattr(self, "refresh_library"):
            self.refresh_library()
        if hasattr(self, "refresh_instances"):
            self.refresh_instances()
        if hasattr(self, "refresh_side_instances"):
            self.refresh_side_instances()
        self.play_status_var.set(f"{len(options)} versions available")

    def entry_for(self, version_id):
        return (self.versions.get(version_id) or self.local_profiles.get(version_id)
                or self.all_versions.get(version_id))

    # ------------------------------------------------------------ account
    def open_login(self):
        login_dialog.open(self)

    def set_account(self, account):
        self.account = account
        auth.save_account(ACCOUNT, account)
        self.account_var.set(account["name"])
        self.account_type_var.set("Microsoft" if account.get("user_type") == "msa"
                                  else "Offline")
        if hasattr(self, "skin_path_var"):
            local = self.local_skin_path(account["name"])
            self.skin_path_var.set(str(local) if local.exists() else "")
        self.toast(f"Signed in as {account['name']}")

    def offline_login(self, name):
        name = name.strip()
        if not name:
            self.toast("Type a nickname first.")
            return False
        self.set_account(auth.offline_account(name))
        return True

    def logout(self):
        self.account = None
        ACCOUNT.unlink(missing_ok=True)
        self.account_type_var.set("Offline")
        self.toast("Signed out.")

    # ------------------------------------------------------------ launch
    def on_play(self):
        self.play_version(self.version_var.get())

    def play_version(self, version_id, server=None):
        if self.busy:
            return
        entry = self.entry_for(version_id)
        if not entry:
            self.toast("Pick a version first.")
            return
        self.version_var.set(version_id)
        if not self.account:
            self.offline_login(self.account_var.get() or "Player")
        account = self.account
        ram = int(self.ram_var.get())
        java_setting = self.java_var.get()
        game_dir = self.game_dir_var.get()
        keep_open = bool(self.keep_open_var.get())
        self.set_busy(True)
        self._reset_progress()
        threading.Thread(target=self._play_worker,
                         args=(entry, account, java_setting, ram, game_dir, keep_open,
                               server),
                         daemon=True).start()

    def _play_worker(self, entry, account, java_setting, ram_mb, game_dir, keep_open,
                     server=None):
        started = time.time()
        try:
            DATA.mkdir(parents=True, exist_ok=True)
            self.log(f"--- Preparing {entry['id']} ---")
            active_mods = mods.sync_to_game(self.mods_root, entry["id"], game_dir)
            if active_mods:
                self.log(f"Mods for {entry['id']}: {active_mods} enabled")
            data = core.version_data(entry, DATA)
            needed = core.required_java(data, DATA)
            java_path, major = java.find_java(HERE, java_setting or None)
            if not java_path or (major and major < needed):
                reason = "not found" if not java_path else f"Java {major} is too old"
                self.log(f"Java {reason} (need {needed}+) - downloading Temurin {needed}...")
                java_path = java.download_java(HERE, self.progress, needed)
                major = java.java_major(java_path)
                self.ui(self.java_var.set, str(java_path))
            self.log(f"Java {major}: {java_path}")
            if java_setting != str(java_path):
                self.ui(self.java_var.set, str(java_path))

            if account.get("user_type") != "msa":
                local_skin = self.local_skin_path(account["name"])
                if local_skin.exists():
                    self.log(f"Offline skin: {local_skin.name} (shown in-game only with "
                             "a skin plugin or mod).")

            self.log(f"Downloading files for {entry['id']}...")
            ctx = core.prepare_version(data, DATA, progress=self.progress, log=self.log)

            proc = core.launch(ctx, java_path, ram_mb, account["name"], account["uuid"],
                               account["token"], game_dir, DATA,
                               account.get("user_type", "legacy"), log=self.log,
                               server=server)
            self.process = proc
            self.ui(self.play_status_var.set, "Minecraft is running")
            if not keep_open:
                self.ui(self.withdraw)
            for line in proc.stdout:
                self.log(line.rstrip())
            code = proc.wait()
            self.log(f"Minecraft exited with code {code}")
            self.ui(self._add_playtime, int(time.time() - started))
            if code != 0:
                diagnosis = diagnostics.diagnose(game_dir, since=started - 5)
                if diagnosis:
                    self.ui(crash_dialog.show, self, diagnosis)
        except Exception as exc:
            self.log(f"ERROR: {exc}")
            self.ui(self.open_console)
            self.ui(self.toast, f"Launch failed: {exc}")
        finally:
            self.process = None
            self.ui(self.set_busy, False)
            self.ui(self._reset_progress)
            if not keep_open:
                self.ui(self.deiconify)

    # ------------------------------------------------------------ console
    def open_console(self):
        if self.log_window is not None and self.log_window.winfo_exists():
            self.log_window.deiconify()
            return
        win = ctk.CTkToplevel(self)
        win.title("Console")
        win.geometry("780x380")
        win.configure(fg_color=theme.BG)
        win.transient(self)
        top = ctk.CTkFrame(win, fg_color="transparent")
        top.pack(fill="x", padx=14, pady=(12, 0))
        ctk.CTkLabel(top, text="Console", font=self.fonts["h2"],
                     text_color=theme.TEXT).pack(side="left")
        ctk.CTkButton(top, text="Open logs folder", width=120, height=26,
                      corner_radius=8, font=self.fonts["small"],
                      fg_color=theme.SURFACE_2, hover_color=theme.BORDER,
                      text_color=theme.TEXT,
                      command=self.open_logs_folder).pack(side="right")
        ctk.CTkButton(top, text="Diagnose crash", width=110, height=26,
                      corner_radius=8, font=self.fonts["small"],
                      fg_color=theme.RED_DIM, hover_color=theme.RED,
                      text_color=theme.RED_HOVER,
                      command=self.diagnose_crash).pack(side="right", padx=(0, 6))
        self.log_text = ctk.CTkTextbox(win, fg_color=theme.CONSOLE_BG,
                                      text_color=theme.TEXT_SOFT,
                                      font=("Consolas", 11), corner_radius=10,
                                      wrap="word")
        self.log_text.pack(fill="both", expand=True, padx=14, pady=(8, 14))
        self.log_text.configure(state="disabled")
        self.log_window = win

    def log(self, message):
        self.ui(self._append_log, str(message))

    def _append_log(self, text):
        try:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_file, "a", encoding="utf-8") as handle:
                handle.write(text + "\n")
        except OSError:
            pass
        if self.log_text is not None and self.log_text.winfo_exists():
            self.log_text.configure(state="normal")
            self.log_text.insert("end", text + "\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

    def open_logs_folder(self):
        import os
        folder = self.log_file.parent
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(folder)

    def diagnose_crash(self):
        diagnosis = diagnostics.diagnose(self.game_dir_var.get())
        if diagnosis:
            crash_dialog.show(self, diagnosis)
        else:
            self.toast("No crash report found yet.")

    # ------------------------------------------------------------ settings
    def browse_java(self):
        path = filedialog.askopenfilename(
            filetypes=[("Java executable", "java.exe"), ("All files", "*.*")])
        if path:
            self.java_var.set(path)

    def browse_game_dir(self):
        path = filedialog.askdirectory()
        if path:
            self.game_dir_var.set(path)

    def open_game_dir(self):
        import os
        path = Path(self.game_dir_var.get())
        path.mkdir(parents=True, exist_ok=True)
        os.startfile(path)

    def detect_java(self):
        def work():
            path, major = java.find_java(HERE, None)
            if path:
                self.ui(self.java_var.set, str(path))
                self.ui(self.toast, f"Found Java {major}: {path}")
            else:
                self.ui(self.toast, "No Java found - use Download Java.")
        threading.Thread(target=work, daemon=True).start()

    def download_java(self):
        if self.busy:
            return
        self.set_busy(True)
        self._reset_progress()
        self.log("Downloading Temurin JRE 25...")

        def work():
            try:
                path = java.download_java(HERE, self.progress, 25)
                self.ui(self.java_var.set, str(path))
                self.log(f"Java installed: {path}")
                self.ui(self.toast, "Java 25 installed.")
            except Exception as exc:
                self.log(f"Java download failed: {exc}")
                self.ui(self.toast, f"Java download failed: {exc}")
            finally:
                self.ui(self.set_busy, False)
                self.ui(self._reset_progress)

        threading.Thread(target=work, daemon=True).start()

    def instance_mods_dir(self, version_id=None):
        return mods.instance_mods_dir(self.mods_root,
                                      version_id or self.version_var.get())

    def local_skin_path(self, name=None):
        name = (name or self.account_var.get()).strip() or "Player"
        safe = "".join(c for c in name if c.isalnum() or c in "-_") or "Player"
        return DATA / "skins" / f"{safe}.png"

    def _save_local_skin(self, path):
        target = self.local_skin_path()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(Path(path).read_bytes())
        except OSError as exc:
            self.toast(f"Could not save skin: {exc}")
            return
        if hasattr(self, "skin_path_var"):
            self.skin_path_var.set(str(target))
        self._sync_skin_to_mod(target)
        self.toast(f"Skin saved for {self.account_var.get()} (offline).")

    def _sync_skin_to_mod(self, skin_file):
        name = self.account_var.get().strip() or "Player"
        dest = (Path(self.game_dir_var.get()) / "CustomSkinLoader" / "LocalSkin"
                / "skins" / f"{name}.png")
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(Path(skin_file).read_bytes())
            skins.prioritize_local_skin(self.game_dir_var.get())
        except OSError:
            pass

    def install_skin_mod(self):
        if "fabric" not in self.version_var.get().lower():
            self.toast("The skin mod needs a Fabric instance.")
            return
        mc = mods.mc_version_from(self.version_var.get())
        game_dir = self.game_dir_var.get()
        name = self.account_var.get()
        instance = self.instance_mods_dir()
        self.toast("Installing CustomSkinLoader…")

        def work():
            try:
                for slug in ("customskinloader", "fabric-api"):
                    path = mods.install_modrinth(slug, mc, "fabric", game_dir,
                                                self.progress, mods_target=instance)
                    self.log(f"Installed {path.name}")
                local = self.local_skin_path(name)
                if local.exists():
                    target = (Path(game_dir) / "CustomSkinLoader" / "LocalSkin"
                              / "skins" / f"{name}.png")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(local.read_bytes())
                self.ui(self.toast, "Skin mod installed - your skin will show in-game.")
            except Exception as exc:
                self.ui(self.toast, f"Skin mod install failed: {exc}")

        threading.Thread(target=work, daemon=True).start()

    def local_cape_path(self, name=None):
        name = (name or self.account_var.get()).strip() or "Player"
        safe = "".join(c for c in name if c.isalnum() or c in "-_") or "Player"
        return DATA / "skins" / "capes" / f"{safe}.png"

    def set_cape(self, path):
        path = Path(path)
        if not path.is_file():
            self.toast("Choose a cape PNG first.", "error")
            return
        try:
            from PIL import Image
            with Image.open(path) as image:
                if image.format != "PNG" or image.size not in ((64, 32), (64, 64)):
                    self.toast("Cape must be a 64×32 or 64×64 PNG.", "error")
                    return
        except OSError:
            self.toast("Invalid PNG file.", "error")
            return
        target = self.local_cape_path()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())
            skins.sync_cape_to_mod(self.game_dir_var.get(),
                                   self.account_var.get(), target)
        except OSError as exc:
            self.toast(f"Could not save cape: {exc}", "error")
            return
        if hasattr(self, "cape_path_var"):
            self.cape_path_var.set(str(target))
        if hasattr(self, "refresh_cape_list"):
            self.refresh_cape_list()
        self.toast(f"Cape saved for {self.account_var.get()}", "ok")

    def clear_cape(self):
        name = self.account_var.get()
        for path in (self.local_cape_path(name),
                     Path(self.game_dir_var.get()) / "CustomSkinLoader"
                     / "LocalSkin" / "capes" / f"{name}.png"):
            path.unlink(missing_ok=True)
        if hasattr(self, "cape_path_var"):
            self.cape_path_var.set("")
        if hasattr(self, "refresh_cape_list"):
            self.refresh_cape_list()
        self.toast("Cape removed.")

    def install_lite_shader(self):
        """Install the VoxelSpire Lite shader for weak GPUs."""
        if "fabric" not in self.version_var.get().lower():
            self.toast("Shaders need a Fabric instance first.", "warn")
            return
        mc = mods.mc_version_from(self.version_var.get())
        folder = self.instance_mods_dir()
        game_dir = self.game_dir_var.get()
        self.toast("Installing VoxelSpire Lite shader…")

        def work():
            try:
                results = voxel_features.install_lite_shader(
                    mc, game_dir, folder, self.progress,
                    log=lambda m: self.ui(self.log, m))
                self.ui(self.reload_mods)
                self.ui(self.toast, "VoxelSpire Lite shader installed (" +
                        ", ".join(results) + ")", "ok")
                self.ui(self._signal_progress, True)
            except Exception as exc:
                self.ui(self.show_error, "Shader install failed", str(exc))
                self.ui(self._signal_progress, False)

        threading.Thread(target=work, daemon=True).start()

    def one_click_setup(self):
        """VoxelSpire-only: apply skin/cape + exclusive pack + skin server."""
        if "fabric" not in self.version_var.get().lower():
            self.toast("Select a Fabric instance first, then run VoxelSpire Setup.",
                       "warn")
            return
        self.set_busy(True)
        self.open_console()
        self.log("--- VoxelSpire One-Click Setup ---")
        folder = self.instance_mods_dir()
        game_dir = self.game_dir_var.get()
        name = self.account_var.get()
        skin = self.local_skin_path(name)
        cape = self.local_cape_path(name)

        def work():
            try:
                voxel_features.enable_exclusive(self)
                if cape.exists():
                    skins.sync_cape_to_mod(game_dir, name, cape)
                    self.log(f"Cape ready: {cape.name}")
                if skin.exists():
                    self.log(f"Skin ready: {skin.name}")
                mc = mods.mc_version_from(self.version_var.get())
                installed, skipped, failed = voxel_features.install_pack(
                    mc, game_dir, folder, self.progress,
                    log=lambda m: self.ui(self.log, m))
                shader = voxel_features.install_lite_shader(
                    mc, game_dir, folder, self.progress,
                    log=lambda m: self.ui(self.log, m))
                self.log(f"VoxelSpire Lite shader: {', '.join(shader)}")
                self.ui(self.reload_mods)
                if hasattr(self, "refresh_voxel_pack"):
                    self.ui(self.refresh_voxel_pack)
                message = (f"VoxelSpire Setup done: {len(installed)} installed, "
                           f"{len(skipped)} ready" +
                           (f", {len(failed)} skipped" if failed else ""))
                self.ui(self.toast, message, "ok" if not failed else "warn")
                self.ui(self._signal_progress, not failed)
            except Exception as exc:
                self.ui(self.show_error, "VoxelSpire Setup failed", str(exc))
                self.ui(self._signal_progress, False)
            finally:
                self.ui(self.set_busy, False)

        threading.Thread(target=work, daemon=True).start()

    def install_voxel_pack(self, status=None):
        """Install the VoxelSpire-only pack for the current Fabric instance."""
        if "fabric" not in self.version_var.get().lower():
            self.toast("Create a Fabric instance first (+ in the sidebar).", "warn")
            return
        mc = mods.mc_version_from(self.version_var.get())
        folder = self.instance_mods_dir()
        game_dir = self.game_dir_var.get()
        if status is not None:
            status.configure(text="Installing VoxelSpire pack…")
        self.toast("Installing VoxelSpire exclusive pack…")

        def work():
            installed, skipped, failed = voxel_features.install_pack(
                mc, game_dir, folder, self.progress, log=lambda m: self.ui(self.log, m))
            voxel_features.enable_exclusive(self)
            self.ui(self.reload_mods)
            message = f"VoxelSpire pack: {len(installed)} installed"
            if skipped:
                message += f", {len(skipped)} already present"
            if failed:
                message += f", {len(failed)} skipped"
            if status is not None:
                self.ui(status.configure, {"text": message})
            self.ui(self.toast, message, "ok" if not failed else "warn")
            self.ui(self._signal_progress, not failed)

        threading.Thread(target=work, daemon=True).start()

    def publish_skin(self):
        server = self.skin_server_var.get().strip()
        if not server:
            self.toast("Set the skin server URL in Settings first.")
            return
        skin_file = self.skin_path_var.get() if hasattr(self, "skin_path_var") else ""
        target = Path(skin_file) if skin_file else self.local_skin_path()
        if not target.exists():
            self.toast("Choose or save a skin first.")
            return
        name = self.account_var.get()
        game_dir = self.game_dir_var.get()

        def work():
            try:
                result = skins.publish_skin(server, name, target)
                skins.configure_provider(game_dir, server)
                hashed = str(result.get("hash", ""))[:8]
                self.ui(self.toast, f"Skin published for {name} ({hashed}…)")
            except Exception as exc:
                self.ui(self.toast, f"Publish failed: {exc}")

        threading.Thread(target=work, daemon=True).start()

    def lookup_skin(self, name):
        name = name.strip()
        if not name:
            self.toast("Type a player name first.")
            return
        folder = DATA / "skins"
        self.toast(f"Looking up {name}…")

        def work():
            try:
                path = skins.fetch_player_skin(name, folder)
                self.ui(self._after_lookup, path)
            except Exception as exc:
                self.ui(self.toast, f"Skin lookup failed: {exc}")

        threading.Thread(target=work, daemon=True).start()

    def _after_lookup(self, path):
        if hasattr(self, "skin_path_var"):
            self.skin_path_var.set(str(path))
        if hasattr(self, "refresh_skin_list"):
            self.refresh_skin_list()
        self.toast(f"Loaded skin: {Path(path).stem}")

    def use_skin(self, path):
        path = Path(path)
        if not path.is_file():
            return
        if self.account and self.account.get("user_type") == "msa":
            self.toast("Signed-in account: use Upload skin to apply it on Mojang.")
        target = self.local_skin_path()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())
        except OSError as exc:
            self.toast(f"Could not save skin: {exc}")
            return
        if hasattr(self, "skin_path_var"):
            self.skin_path_var.set(str(target))
        self._sync_skin_to_mod(target)
        self.toast(f"Skin set for {self.account_var.get()}.")

    def open_instance_dialog(self):
        instance_dialog.open(self)

    def delete_profile(self, version_id):
        if version_id not in self.local_profiles:
            return
        if self.busy:
            self.toast("Wait for the current task to finish.")
            return
        from tkinter import messagebox
        if not messagebox.askyesno("Delete instance",
                                  f"Delete {version_id} and its files?"):
            return
        import shutil
        shutil.rmtree(DATA / "versions" / version_id, ignore_errors=True)
        self.local_profiles.pop(version_id, None)
        if self.version_var.get() == version_id:
            options = [v for v in self.version_options() if v != version_id]
            self.version_var.set(options[0] if options else "")
        self.version_menu.configure(values=self.version_options())
        if hasattr(self, "refresh_library"):
            self.refresh_library()
        if hasattr(self, "refresh_instances"):
            self.refresh_instances()
        if hasattr(self, "refresh_side_instances"):
            self.refresh_side_instances()
        self.toast(f"Deleted {version_id}")

    def create_instance(self, name, version_id, loader, launch_after=False):
        if not version_id or version_id == "Loading…":
            self.toast("Choose a Minecraft version first.")
            return
        if loader == "Vanilla":
            self.version_var.set(version_id)
            self.toast(f"Instance ready: {name or version_id}")
            if launch_after:
                self.on_play()
            return
        if loader != "Fabric":
            self.toast(f"{loader} installer is coming soon - use Fabric or Vanilla.")
            return
        self.toast(f"Installing Fabric for {version_id}…")

        def work():
            try:
                entry = mods.install_fabric(version_id, DATA)
                self.local_profiles[entry["id"]] = entry
                self.ui(self._after_instance, entry, name, launch_after)
            except Exception as exc:
                self.ui(self.toast, f"Fabric install failed: {exc}")

        threading.Thread(target=work, daemon=True).start()

    def _after_instance(self, entry, name, launch_after):
        self.version_menu.configure(values=self.version_options())
        self.version_var.set(entry["id"])
        if hasattr(self, "refresh_library"):
            self.refresh_library()
        if hasattr(self, "refresh_instances"):
            self.refresh_instances()
        if hasattr(self, "refresh_side_instances"):
            self.refresh_side_instances()
        self.toast(f"Instance ready: {name or entry['id']}")
        if launch_after:
            self.on_play()

    # ------------------------------------------------------------ community
    def open_link(self, variable, label):
        url = variable.get().strip()
        if not url:
            self.show_page("settings")
            self.toast(f"Add your {label} link in Settings first.")
            return
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        webbrowser.open(url)
        self.toast(f"Opening {label}…")

    def open_discord(self):
        self.open_link(self.discord_var, "Discord")

    def open_youtube(self):
        self.open_link(self.youtube_var, "YouTube")

    def open_url(self, url):
        if url:
            webbrowser.open(url)
            self.toast("Opening link…")

    def copy_ip(self, address):
        try:
            self.clipboard_clear()
            self.clipboard_append(address)
            self.toast(f"Copied {address}")
        except tk.TclError:
            self.toast(f"Copy failed: {address}")

    def join_server(self, address):
        self.play_version(self.version_var.get(), server=address)

    def copy_diagnostics(self):
        import platform
        import sys
        lines = [
            f"VoxelSpire Launcher {about_view.VERSION}",
            f"OS: {platform.system()} {platform.release()} ({platform.machine()})",
            f"Python: {sys.version.split()[0]}",
            f"Java: {self.java_var.get() or 'not set'}",
            f"RAM: {int(self.ram_var.get())} MB",
            f"Version: {self.version_var.get()}",
            f"Game folder: {self.game_dir_var.get()}",
            f"Log file: {self.log_file}",
        ]
        try:
            self.clipboard_clear()
            self.clipboard_append("\n".join(lines))
            self.toast("Diagnostics copied - paste them in Discord.")
        except tk.TclError:
            self.toast("Could not copy to the clipboard.")

    def send_feedback(self, text, status=None):
        text = (text or "").strip()
        if not text:
            if status is not None:
                status.configure(text="Write something first.")
            return
        webhook = self.webhook_var.get().strip()
        if not webhook:
            try:
                self.clipboard_clear()
                self.clipboard_append(text)
            except tk.TclError:
                pass
            webbrowser.open(self.discord_var.get() or "https://discord.gg/z6NbNNf59B")
            if status is not None:
                status.configure(text="Copied - paste it in our Discord.")
            self.toast("Copied your message - paste it on Discord.")
            return
        if status is not None:
            status.configure(text="Sending…")
        message = f"**VoxelSpire feedback**\n{text[:1800]}"

        def work():
            try:
                payload = json.dumps({"content": message}).encode("utf-8")
                request = urllib.request.Request(
                    webhook, data=payload, headers={
                        "Content-Type": "application/json",
                        "User-Agent": "VoxelSpire/1.0"})
                with urllib.request.urlopen(request, timeout=20) as response:
                    response.read()
                if status is not None:
                    self.ui(status.configure, {"text": "Sent - thank you!"})
                self.ui(self.toast, "Feedback sent, thanks!")
            except Exception as exc:
                if status is not None:
                    self.ui(status.configure, {"text": f"Send failed: {exc}"})
                self.ui(self.toast, f"Feedback failed: {exc}")

        threading.Thread(target=work, daemon=True).start()

    def upload_skin(self, path, variant="classic"):
        if not path or not Path(path).is_file():
            self.toast("Choose a skin file first.")
            return
        if not self.account or self.account.get("user_type") != "msa":
            self._save_local_skin(path)
            return
        token = self.account["token"]

        def work():
            try:
                auth.upload_skin(token, path, variant)
                self.ui(self.toast, "Skin uploaded ✓")
            except Exception as exc:
                self.ui(self.toast, f"Skin upload failed: {exc}")

        threading.Thread(target=work, daemon=True).start()


def main():
    ctk.set_appearance_mode("dark")
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()

