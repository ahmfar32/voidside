"""Sign-in dialog: Microsoft device-code flow or an offline nickname."""
import threading
import webbrowser

import customtkinter as ctk

import auth
import theme


def open(app):
    if app.login_window is not None and app.login_window.winfo_exists():
        app.login_window.focus()
        return
    win = ctk.CTkToplevel(app)
    win.title("Sign in · VoxelSpire")
    win.geometry("430x520")
    win.configure(fg_color=theme.BG)
    win.transient(app)
    win.grab_set()
    app.login_window = win

    ctk.CTkLabel(win, text="", image=theme.logo((72, 72)),
                 fg_color="transparent").pack(pady=(26, 4))
    ctk.CTkLabel(win, text="Sign in to VoxelSpire", font=app.fonts["h1"],
                 text_color=theme.TEXT).pack()
    ctk.CTkLabel(win, text="Use your Microsoft account to play online,\n"
                          "or continue offline with a nickname.",
                 font=app.fonts["small"], text_color=theme.MUTED,
                 justify="center").pack(pady=(6, 20))

    ctk.CTkButton(win, text="Continue with Microsoft", font=app.fonts["h2"],
                  height=42, corner_radius=10, fg_color=theme.BLUE,
                  hover_color=theme.BLUE_HOVER,
                  command=lambda: _microsoft(app, win)).pack(fill="x", padx=30)
    ctk.CTkLabel(win, text="or", font=app.fonts["small"],
                 text_color=theme.MUTED).pack(pady=10)
    nickname = ctk.CTkEntry(win, placeholder_text="Nickname", height=40,
                           font=app.fonts["body"], fg_color=theme.SURFACE_2,
                           border_color=theme.BORDER, text_color=theme.TEXT)
    nickname.pack(fill="x", padx=30)
    ctk.CTkButton(win, text="Play offline", font=app.fonts["h2"], height=42,
                  corner_radius=10, fg_color=theme.RED, hover_color=theme.RED_HOVER,
                  command=lambda: _offline(app, win, nickname.get())
                  ).pack(fill="x", padx=30, pady=10)
    ctk.CTkButton(win, text="Cancel", font=app.fonts["small"], height=32,
                  fg_color="transparent", hover_color=theme.SURFACE_2,
                  text_color=theme.MUTED, command=win.destroy).pack(pady=(0, 20))


def _offline(app, win, name):
    if app.offline_login(name):
        win.destroy()


def _microsoft(app, win):
    win.destroy()
    threading.Thread(target=_login_worker, args=(app,), daemon=True).start()


def _login_worker(app):
    dialog = {"cancel": False, "window": None}
    try:
        app.ui(app.toast, "Requesting a Microsoft sign-in code…")
        device = auth.start_device_login()
        app.ui(_show_code, app, device, dialog)
        account = auth.login_microsoft(device, cancelled=lambda: dialog["cancel"])
        app.ui(app.set_account, account)
    except Exception as exc:
        app.ui(app.toast, f"Login failed: {exc}")
    finally:
        if dialog.get("window"):
            app.ui(dialog["window"].destroy)


def _show_code(app, device, dialog):
    win = ctk.CTkToplevel(app)
    win.title("Microsoft sign-in")
    win.geometry("420x360")
    win.configure(fg_color=theme.BG)
    win.transient(app)
    win.grab_set()
    dialog["window"] = win

    ctk.CTkLabel(win, text="Open this page in your browser:", font=app.fonts["body"],
                 text_color=theme.TEXT).pack(pady=(24, 6))
    link = ctk.CTkLabel(win, text=device.verification_uri, text_color=theme.BLUE,
                       cursor="hand2", font=app.fonts["body"])
    link.pack()
    link.bind("<Button-1>", lambda _e: webbrowser.open(device.verification_uri))
    ctk.CTkLabel(win, text="and enter this code:", font=app.fonts["body"],
                 text_color=theme.TEXT).pack(pady=(16, 8))
    ctk.CTkLabel(win, text=device.user_code, font=ctk.CTkFont("Consolas", 26, "bold"),
                 fg_color=theme.SURFACE_2, corner_radius=10,
                 text_color=theme.TEXT).pack(padx=30, ipadx=20, ipady=8)

    row = ctk.CTkFrame(win, fg_color="transparent")
    row.pack(pady=18)
    ctk.CTkButton(row, text="Copy code", width=100, height=32, corner_radius=8,
                  fg_color=theme.SURFACE_2, hover_color=theme.BORDER,
                  text_color=theme.TEXT, font=app.fonts["small"],
                  command=lambda: (win.clipboard_clear(),
                                   win.clipboard_append(device.user_code))
                  ).pack(side="left", padx=4)
    ctk.CTkButton(row, text="Open browser", width=110, height=32, corner_radius=8,
                  fg_color=theme.BLUE, hover_color=theme.BLUE_HOVER,
                  font=app.fonts["small"],
                  command=lambda: webbrowser.open(device.verification_uri)
                  ).pack(side="left", padx=4)
    ctk.CTkButton(win, text="Cancel", width=90, height=30, corner_radius=8,
                  fg_color="transparent", hover_color=theme.SURFACE_2,
                  text_color=theme.MUTED, font=app.fonts["small"],
                  command=lambda: dialog.__setitem__("cancel", True)
                  ).pack(pady=(0, 18))
    win.protocol("WM_DELETE_WINDOW", lambda: dialog.__setitem__("cancel", True))
