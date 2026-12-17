"""SubCraft - a small Minecraft launcher (Tkinter UI)."""
import json
import queue
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import auth
import core
import java
import pages
import theme

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
CONFIG = HERE / "config.json"
ACCOUNT = HERE / "account.json"


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("SubCraft Launcher")
        self.root.geometry("1060x680")
        self.root.minsize(940, 600)

        self.cfg = self._load_config()
        self.account = auth.load_account(ACCOUNT)
        self.entries = {}
        self.visible_ids = []
        self.chips = {}
        self.nav_buttons = {}
        self.pages = {}
        self.current_page = "home"
        self.busy = False
        self.process = None
        self._cancel_login = False
        self._prog = (0, 1)
        self._prog_lock = threading.Lock()
        self._ui_queue = queue.Queue()

        self.version_var = tk.StringVar(value=self.cfg["version"])
        self.version_var.trace_add("write", lambda *_: self.update_selected())

        self.build_ui()
        self.apply_account_label()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(150, self._tick_progress)
        self.root.after(50, self._drain_ui)
        self.reload_versions_async()

    # ------------------------------------------------------------ config
    def _load_config(self):
        defaults = {"version": "", "ram": 2048, "java": "", "game_dir": str(DATA / "game"),
                    "snapshots": False}
        try:
            defaults.update(json.loads(CONFIG.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
        return defaults

    def _save_config(self):
        self.cfg.update(version=self.version_var.get(), ram=int(self.ram_var.get()),
                        java=self.java_var.get(), game_dir=self.game_dir_var.get(),
                        snapshots=self.snap_var.get())
        CONFIG.write_text(json.dumps(self.cfg, indent=2), encoding="utf-8")

    def _on_close(self):
        self._save_config()
        if self.process and self.process.poll() is None:
            if not messagebox.askyesno("Quit", "Minecraft is running. Close the launcher anyway?"):
                return
        self.root.destroy()

    # ------------------------------------------------------------ layout
    def build_ui(self):
        theme.setup(self.root)
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(1, weight=1)
        pages.sidebar(self)

        main = tk.Frame(self.root, bg=theme.BG)
        main.grid(row=0, column=1, sticky="nsew", padx=16, pady=12)
        main.grid_rowconfigure(1, weight=1)
        main.grid_columnconfigure(0, weight=1)
        pages.header(self, main)

        container = tk.Frame(main, bg=theme.BG)
        container.grid(row=1, column=0, sticky="nsew")
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)
        for name, builder in (("home", pages.home), ("versions", pages.versions),
                              ("account", pages.account), ("settings", pages.settings)):
            page = tk.Frame(container, bg=theme.BG)
            page.grid(row=0, column=0, sticky="nsew")
            builder(self, page)
            self.pages[name] = page

        bottom = tk.Frame(main, bg=theme.BG)
        bottom.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        self.status = tk.Label(bottom, text="Ready", bg=theme.BG, fg=theme.MUTED,
                               anchor="w", font=(theme.FONT, 9))
        self.status.pack(fill="x")
        self.bar = ttk.Progressbar(bottom, style="Accent.Horizontal.TProgressbar", maximum=100)
        self.bar.pack(fill="x", pady=(4, 0))
        pages.right_panel(self)
        self.show_page("home")

    def show_page(self, name):
        self.current_page = name
        self.pages[name].tkraise()
        for key, btn in self.nav_buttons.items():
            active = key == name
            btn.configure(bg=theme.ACCENT if active else theme.SIDEBAR,
                          fg="white" if active else theme.MUTED)
        if name == "versions":
            self.fill_version_list()

    def update_selected(self):
        vid = self.version_var.get() or "–"
        self.selected_label.configure(text=vid)
        self.status_version.configure(text=f"Version: {vid}")
        name = self.account["name"] if self.account else (self.offline_name.get().strip() or "Player")
        self.player_label.configure(text=f"Playing as {name}")
        self.update_chips()

    # ------------------------------------------------------------ helpers
    def ui(self, fn, *args):
        """Run fn on the Tk thread (safe to call from workers)."""
        self._ui_queue.put((fn, args))

    def _drain_ui(self):
        try:
            while True:
                fn, args = self._ui_queue.get_nowait()
                fn(*args)
        except queue.Empty:
            pass
        self.root.after(50, self._drain_ui)

    def log(self, message):
        self.ui(self._log, str(message))

    def _log(self, message):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def set_status(self, text):
        self.ui(self.status.configure, {"text": text})

    def progress(self, done, total):
        with self._prog_lock:
            self._prog = (done, max(total, 1))

    def _tick_progress(self):
        with self._prog_lock:
            done, total = self._prog
        self.bar.configure(value=min(100, done * 100 / total if total else 0))
        self.root.after(150, self._tick_progress)

    def set_busy(self, busy):
        self.busy = busy
        self.ui(self.play_btn.set_enabled, not busy)
        self.ui(self.status_state.configure,
                {"text": "● Busy" if busy else "● Ready",
                 "fg": theme.ACCENT if busy else theme.GREEN})

    def ask_yes_no(self, title, message):
        result = {}
        done = threading.Event()

        def ask():
            result["value"] = messagebox.askyesno(title, message)
            done.set()

        self.ui(ask)
        done.wait()
        return result.get("value", False)

    # ------------------------------------------------------------ versions
    def reload_versions_async(self):
        show_snapshots = self.snap_var.get()
        threading.Thread(target=self.refresh_versions, args=(show_snapshots,),
                         daemon=True).start()

    def refresh_versions(self, show_snapshots=False):
        try:
            manifest = core.fetch_version_manifest()
        except Exception as exc:
            self.log(f"Could not fetch versions: {exc}")
            return
        entries = [v for v in manifest["versions"]
                   if show_snapshots or v["type"] == "release"]
        self.entries = {v["id"]: v for v in entries}
        latest = manifest["latest"]["snapshot" if show_snapshots else "release"]
        self.ui(self._after_versions, latest, len(entries))

    def _after_versions(self, latest, count):
        if self.version_var.get() not in self.entries:
            self.version_var.set(latest if latest in self.entries else next(iter(self.entries), ""))
        self.fill_version_list()
        self.fill_chips()
        self.status.configure(text=f"{count} versions available")

    def fill_version_list(self):
        query = self.search_var.get().strip().lower()
        self.visible_ids = [vid for vid in self.entries if query in vid.lower()]
        self.version_list.delete(0, "end")
        for vid in self.visible_ids:
            self.version_list.insert("end", vid)
        current = self.version_var.get()
        if current in self.visible_ids:
            index = self.visible_ids.index(current)
            self.version_list.selection_set(index)
            self.version_list.see(index)

    def on_version_select(self, _event):
        selection = self.version_list.curselection()
        if selection and selection[0] < len(self.visible_ids):
            self.version_var.set(self.visible_ids[selection[0]])

    def fill_chips(self):
        for child in self.chips_row.winfo_children():
            child.destroy()
        self.chips = {}
        for vid in list(self.entries)[:6]:
            btn = theme.FlatButton(self.chips_row, text=vid, padx=8, pady=4, size=8,
                                   command=lambda v=vid: self.version_var.set(v))
            btn.pack(side="left", padx=3)
            self.chips[vid] = btn
        self.update_chips()

    def update_chips(self):
        for vid, btn in self.chips.items():
            selected = vid == self.version_var.get()
            btn._accent = selected
            btn.configure(bg=theme.ACCENT if selected else theme.CARD,
                          fg="white" if selected else theme.TEXT)

    # ------------------------------------------------------------ account
    def apply_account_label(self):
        if self.account:
            kind = "Microsoft" if self.account.get("user_type") == "msa" else "Offline"
            self.account_label.configure(text=f"{self.account['name']}  ({kind})")
            self.account_hint.configure(text="Signed in with Microsoft." if kind == "Microsoft"
                                        else "Playing in offline mode.")
            self.logout_btn.set_enabled(True)
        else:
            self.account_label.configure(text="Not signed in")
            self.account_hint.configure(text="Sign in to play on online servers.")
            self.logout_btn.set_enabled(False)
        self.status_account.configure(text=f"Account: {self.account['name'] if self.account else 'none'}")
        self.update_selected()

    def login_microsoft(self):
        if self.busy:
            return
        self._cancel_login = False
        self.login_btn.set_enabled(False)
        threading.Thread(target=self._login_worker, daemon=True).start()

    def _login_worker(self):
        dialog = {}
        try:
            self.log("Requesting Microsoft device code...")
            device = auth.start_device_login()
            self.ui(self._show_code_dialog, device, dialog)
            account = auth.login_microsoft(device, cancelled=lambda: self._cancel_login)
            auth.save_account(ACCOUNT, account)
            self.account = account
            self.ui(self.apply_account_label)
            self.ui(self.offline_name.set, account["name"])
            self.log(f"Signed in as {account['name']}")
        except Exception as exc:
            self.log(f"Login failed: {exc}")
        finally:
            if dialog.get("window"):
                self.ui(dialog["window"].destroy)
            self.ui(self.login_btn.set_enabled, True)

    def _show_code_dialog(self, device, dialog):
        win = tk.Toplevel(self.root)
        win.title("Microsoft sign-in")
        win.configure(bg=theme.BG)
        win.transient(self.root)
        win.grab_set()
        dialog["window"] = win
        tk.Label(win, text="Open this page in your browser:", bg=theme.BG, fg=theme.TEXT,
                 font=(theme.FONT, 10)).pack(padx=20, pady=(18, 4))
        link = tk.Label(win, text=device.verification_uri, bg=theme.BG, fg=theme.ACCENT,
                        cursor="hand2", font=(theme.FONT, 10, "underline"))
        link.pack(padx=20)
        link.bind("<Button-1>", lambda _e: webbrowser.open(device.verification_uri))
        tk.Label(win, text="and enter this code:", bg=theme.BG, fg=theme.TEXT,
                 font=(theme.FONT, 10)).pack(padx=20, pady=(14, 6))
        tk.Label(win, text=device.user_code, bg=theme.CARD, fg=theme.TEXT,
                 font=(theme.MONO, 24, "bold"), padx=20, pady=10).pack(padx=20)
        row = tk.Frame(win, bg=theme.BG)
        row.pack(pady=14)
        theme.FlatButton(row, text="Copy code", padx=12,
                         command=lambda: (win.clipboard_clear(),
                                          win.clipboard_append(device.user_code))).pack(side="left", padx=4)
        theme.FlatButton(row, text="Open browser", padx=12,
                         command=lambda: webbrowser.open(device.verification_uri)).pack(side="left", padx=4)
        theme.FlatButton(win, text="Cancel", padx=12,
                         command=self._cancel_login_dialog).pack(pady=(0, 18))
        win.protocol("WM_DELETE_WINDOW", self._cancel_login_dialog)

    def _cancel_login_dialog(self):
        self._cancel_login = True

    def use_offline(self):
        name = self.offline_name.get().strip()
        if not name:
            messagebox.showwarning("Name", "Enter a player name")
            return
        self.account = auth.offline_account(name)
        auth.save_account(ACCOUNT, self.account)
        self.apply_account_label()
        self.log(f"Using offline account: {name}")

    def logout(self):
        self.account = None
        ACCOUNT.unlink(missing_ok=True)
        self.apply_account_label()

    # ------------------------------------------------------------ play
    def play(self):
        if self.busy:
            return
        version_id = self.version_var.get()
        if not version_id or version_id not in self.entries:
            messagebox.showwarning("Version", "Pick a version first")
            return
        if self.account:
            account = self.account
        else:
            name = self.offline_name.get().strip()
            if not name:
                messagebox.showwarning("Name", "Enter a player name")
                return
            account = auth.offline_account(name)
        self.set_busy(True)
        self.bar.configure(value=0)
        try:
            ram = int(self.ram_var.get())
        except ValueError:
            ram = 2048
        threading.Thread(target=self._play_worker,
                         args=(self.entries[version_id], account, self.java_var.get(),
                               ram, self.game_dir_var.get()), daemon=True).start()

    def _play_worker(self, entry, account, java_setting, ram_mb, game_dir):
        try:
            DATA.mkdir(parents=True, exist_ok=True)
            self.set_status("Checking Java...")
            java_path, major = java.find_java(HERE, java_setting or None)
            if not java_path:
                if not self.ask_yes_no("Java", "Java was not found. Download it now (~45 MB)?"):
                    return
                self.log("Downloading Java 21 (Temurin JRE)...")
                java_path = java.download_java(HERE, self.progress)
                major = java.java_major(java_path)
                self.ui(self.java_var.set, str(java_path))
                self.log(f"Java ready: {java_path}")
            else:
                self.log(f"Using Java {major}: {java_path}")

            self.set_status(f"Loading {entry['id']}...")
            data = core.version_data(entry, DATA)
            self.log(f"Preparing {data['id']}...")
            ctx = core.prepare_version(data, DATA, progress=self.progress, log=self.log)

            proc = core.launch(ctx, java_path, ram_mb, account["name"],
                               account["uuid"], account["token"], game_dir,
                               DATA, account.get("user_type", "legacy"), log=self.log)
            self.process = proc
            self.set_status("Minecraft is running")
            for line in proc.stdout:
                self.log(line.rstrip())
            code = proc.wait()
            self.log(f"Minecraft exited with code {code}")
            self.set_status("Ready")
        except Exception as exc:
            self.log(f"Error: {exc}")
            self.set_status("Error")
            self.ui(messagebox.showerror, "Error", str(exc))
        finally:
            self.process = None
            self.set_busy(False)
            self.progress(0, 1)

    # ------------------------------------------------------------ misc
    def browse_java(self):
        path = filedialog.askopenfilename(filetypes=[("Java executable", "java.exe"),
                                                    ("All files", "*.*")])
        if path:
            self.java_var.set(path)

    def browse_game_dir(self):
        path = filedialog.askdirectory()
        if path:
            self.game_dir_var.set(path)

    def download_java_async(self):
        if self.busy:
            return
        self.set_busy(True)

        def work():
            try:
                self.log("Downloading Java 21 (Temurin JRE)...")
                path = java.download_java(HERE, self.progress)
                self.ui(self.java_var.set, str(path))
                self.log(f"Java ready: {path}")
            except Exception as exc:
                self.log(f"Java download failed: {exc}")
            finally:
                self.set_busy(False)
                self.progress(0, 1)

        threading.Thread(target=work, daemon=True).start()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
