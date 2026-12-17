"""New-instance dialog: name, Minecraft version and mod loader."""
import customtkinter as ctk

import theme

LOADERS = ["Vanilla", "Fabric", "Forge", "NeoForge", "Quilt"]


def open(app):
    if app.instance_window is not None and app.instance_window.winfo_exists():
        app.instance_window.focus()
        return
    win = ctk.CTkToplevel(app)
    win.title("New Instance")
    win.geometry(f"600x560+{app.winfo_rootx() + 90}+{app.winfo_rooty() + 50}")
    win.configure(fg_color=theme.SURFACE)
    win.transient(app)
    win.grab_set()
    app.instance_window = win

    head = ctk.CTkFrame(win, fg_color="transparent")
    head.pack(fill="x", padx=24, pady=(20, 8))
    ctk.CTkLabel(head, text="New Instance", font=app.fonts["hero"],
                 text_color=theme.TEXT).pack(side="left")
    ctk.CTkButton(head, text="✕", width=32, height=32, corner_radius=8,
                  fg_color=theme.SURFACE_2, hover_color=theme.BORDER,
                  text_color=theme.TEXT, command=win.destroy).pack(side="right")

    body = ctk.CTkFrame(win, fg_color="transparent")
    body.pack(fill="both", expand=True, padx=24)
    body.grid_columnconfigure(1, weight=1)

    icon = ctk.CTkLabel(body, text="", image=theme.logo((64, 64)), width=92, height=92,
                        fg_color=theme.BG, corner_radius=14)
    icon.grid(row=0, column=0, rowspan=2, sticky="n", padx=(0, 14))

    form = ctk.CTkFrame(body, fg_color="transparent")
    form.grid(row=0, column=1, sticky="ew")
    form.grid_columnconfigure(0, weight=1)

    ctk.CTkLabel(form, text="Instance Name", font=app.fonts["h2"], text_color=theme.TEXT,
                 anchor="w").grid(row=0, column=0, sticky="w")
    name_entry = ctk.CTkEntry(form, placeholder_text="Enter name or leave empty for auto",
                             height=36, font=app.fonts["body"], fg_color=theme.SURFACE_2,
                             border_color=theme.BORDER, text_color=theme.TEXT)
    name_entry.grid(row=1, column=0, sticky="ew", pady=(4, 14))

    vhead = ctk.CTkFrame(form, fg_color="transparent")
    vhead.grid(row=2, column=0, sticky="ew")
    ctk.CTkLabel(vhead, text="Minecraft Version", font=app.fonts["h2"],
                 text_color=theme.TEXT).pack(side="left")
    ctk.CTkSwitch(vhead, text="Show snapshots, historical and local", variable=app.snap_var,
                  command=app.reload_versions, font=app.fonts["tiny"],
                  progress_color=theme.BLUE, button_color=theme.TEXT,
                  fg_color=theme.SURFACE_2).pack(side="right")

    version_menu = ctk.CTkOptionMenu(
        form, values=app.version_options(), variable=app.version_var, height=36,
        font=app.fonts["body"], fg_color=theme.SURFACE_2, button_color=theme.SURFACE_2,
        button_hover_color=theme.BORDER, dropdown_fg_color=theme.SURFACE,
        dropdown_hover_color=theme.BLUE_DIM, dropdown_text_color=theme.TEXT,
        text_color=theme.TEXT)
    version_menu.grid(row=3, column=0, sticky="ew", pady=(4, 14))

    ctk.CTkLabel(form, text="Mod Loader", font=app.fonts["h2"], text_color=theme.TEXT,
                 anchor="w").grid(row=4, column=0, sticky="w")
    loader = ctk.StringVar(value="Vanilla")
    ctk.CTkSegmentedButton(form, values=LOADERS, variable=loader, height=32,
                           font=app.fonts["small"], fg_color=theme.SURFACE_2,
                           selected_color=theme.BLUE, selected_hover_color=theme.BLUE_HOVER,
                           unselected_color=theme.SURFACE_2,
                           unselected_hover_color=theme.BORDER, text_color=theme.TEXT
                           ).grid(row=5, column=0, sticky="ew", pady=(4, 6))

    foot = ctk.CTkFrame(win, fg_color="transparent")
    foot.pack(fill="x", padx=24, pady=(10, 20))
    launch_after = ctk.BooleanVar(value=False)
    ctk.CTkSwitch(foot, text="Launch after install", variable=launch_after,
                  progress_color=theme.BLUE, button_color=theme.TEXT,
                  fg_color=theme.SURFACE_2, font=app.fonts["body"],
                  text_color=theme.TEXT).pack(side="left")

    def create():
        app.create_instance(name_entry.get().strip(), app.version_var.get(),
                            loader.get(), launch_after.get())
        win.destroy()

    ctk.CTkButton(foot, text="Create Instance", height=38, corner_radius=10,
                  font=app.fonts["h2"], fg_color=theme.BLUE, hover_color=theme.BLUE_HOVER,
                  command=create).pack(side="right")
    ctk.CTkButton(foot, text="Cancel", height=38, corner_radius=10, width=90,
                  font=app.fonts["body"], fg_color="transparent",
                  hover_color=theme.SURFACE_2, text_color=theme.TEXT,
                  command=win.destroy).pack(side="right", padx=8)
