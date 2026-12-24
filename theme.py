"""Visual identity for VoxelSpire: palette, fonts and canvas painting."""
import math
import random
import sys
import tkinter as tk
from pathlib import Path

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parent / "assets"

# ---------------------------------------------------------------- palette
BG = "#090A18"           # near-black indigo background
SIDEBAR = "#05060D"      # thin black rail
SURFACE = "#11131F"      # cards
SURFACE_2 = "#191C2D"    # inputs / raised panels
SURFACE_3 = "#222640"    # hover / highest surface
BORDER = "#2A2E47"

TEXT = "#F4F5FA"
TEXT_SOFT = "#C9CCDC"
MUTED = "#9EA3BA"
FAINT = "#6B7090"

GLASS = "#12141F"        # card surface: blends with the gradient like frosted glass
GLASS_BORDER = "#2A2E47"
GLASS_HOVER = "#1B1E30"

RED = "#FF3B30"          # fiery red (primary actions)
RED_HOVER = "#FF5C53"
RED_PRESS = "#D92A22"
RED_GLOW = "#5E1815"     # halo behind the play button
RED_DIM = "#2E1311"
BLUE = "#4C8DFF"         # electric blue (selection / interactive)
BLUE_HOVER = "#74A8FF"
BLUE_PRESS = "#2C6BE0"
BLUE_DIM = "#16224A"

GREEN = "#3DDC84"
GREEN_DIM = "#0E3A22"
AMBER = "#FFB020"
AMBER_DIM = "#3A2A0C"

CONSOLE_BG = "#080910"

# shape language
RADIUS_CARD = 18
RADIUS_CONTROL = 12
RADIUS_CHIP = 8

# fonts (per-OS fallback)
if sys.platform == "win32":
    FONT = "Segoe UI"
    MONO = "Consolas"
elif sys.platform == "darwin":
    FONT = "Helvetica Neue"
    MONO = "Menlo"
else:
    FONT = "DejaVu Sans"
    MONO = "DejaVu Sans Mono"

# ---------------------------------------------------------------- google icons
ICON_FONT_FILE = ASSETS / "fonts" / "VoidSideIcons.otf"
ICON_FONT = "Segoe UI Symbol"
ICON_GLYPHS = {
    "home": "\ue88a", "games": "\uea28", "mods": "\ue87b", "skins": "\ue87c",
    "settings": "\ue8b8", "play": "\ue037", "refresh": "\ue5d5", "search": "\ue8b6",
    "add": "\ue145", "delete": "\ue872", "download": "\uf090", "upload": "\uf09b",
    "check": "\ue5ca", "close": "\ue5cd", "discord": "\ue0bf", "youtube": "\uf06a",
    "memory": "\ue322", "speed": "\ue9e4", "folder": "\ue2c8", "login": "\uea77",
    "logout": "\ue9ba", "bolt": "\uea0b", "tune": "\ue429", "servers": "\ue80b",
    "info": "\ue88e", "feedback": "\ue87f", "bug": "\ue868", "send": "\ue163",
}


def _register_icon_font():
    global ICON_FONT
    if not ICON_FONT_FILE.exists():
        return
    try:
        import ctypes
        added = ctypes.windll.gdi32.AddFontResourceExW(str(ICON_FONT_FILE), 0x10, 0)
        if added:
            ICON_FONT = "VoidSide Icons"
    except (AttributeError, OSError):
        pass


_register_icon_font()


def icon(name):
    return ICON_GLYPHS.get(name, "•")


_ICON_CACHE = {}


def icon_image(name, size=(22, 22), color=None):
    """Icon rendered to a CTkImage (CTkButton drops most PUA glyphs as text)."""
    color = color or MUTED
    key = (name, tuple(size), color)
    if key not in _ICON_CACHE:
        glyph = icon(name)
        render = (size[0] * 2, size[1] * 2)
        image = Image.new("RGBA", render, (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        try:
            font = ImageFont.truetype(str(ICON_FONT_FILE), int(render[1] * 1.1))
        except OSError:
            font = ImageFont.load_default()
        left, top, right, bottom = draw.textbbox((0, 0), glyph, font=font)
        draw.text(((render[0] - (right - left)) / 2 - left,
                   (render[1] - (bottom - top)) / 2 - top), glyph, font=font, fill=color)
        _ICON_CACHE[key] = ctk.CTkImage(light_image=image, dark_image=image, size=size)
    return _ICON_CACHE[key]


def fonts():
    return {
        "hero": ctk.CTkFont(FONT, 36, "bold"),
        "h1": ctk.CTkFont(FONT, 22, "bold"),
        "h2": ctk.CTkFont(FONT, 15, "bold"),
        "body": ctk.CTkFont(FONT, 13),
        "small": ctk.CTkFont(FONT, 11),
        "tiny": ctk.CTkFont(FONT, 10, "bold"),
        "icon": ctk.CTkFont(ICON_FONT, 20),
        "mono": ctk.CTkFont(MONO, 11),
    }


# ---------------------------------------------------------------- widgets
def card(master, **kw):
    opts = dict(fg_color=GLASS, corner_radius=18, border_width=1,
                border_color=GLASS_BORDER)
    opts.update(kw)
    return ctk.CTkFrame(master, **opts)


def badge(master, text, color=BLUE, dim=BLUE_DIM, font=None):
    return ctk.CTkLabel(master, text=f" {text} ", fg_color=dim, text_color=color,
                        corner_radius=6, font=font, height=22)


def _button(master, text, command, fg, hover, color, **kw):
    opts = dict(font=fonts()["small"], height=32, corner_radius=RADIUS_CONTROL,
                fg_color=fg, hover_color=hover, text_color=color,
                command=command)
    opts.update(kw)
    return ctk.CTkButton(master, text=text, **opts)


def primary_button(master, text, command=None, **kw):
    return _button(master, text, command, RED, RED_HOVER, "white", **kw)


def secondary_button(master, text, command=None, **kw):
    return _button(master, text, command, BLUE_DIM, BLUE, BLUE_HOVER, **kw)


def ghost_button(master, text, command=None, **kw):
    return _button(master, text, command, "transparent", SURFACE_3, TEXT_SOFT, **kw)


def entry(master, placeholder="", textvariable=None, **kw):
    opts = dict(font=fonts()["body"], height=34, fg_color=SURFACE_2,
                border_color=BORDER, border_width=1, text_color=TEXT,
                placeholder_text=placeholder)
    if textvariable is not None:
        opts["textvariable"] = textvariable
    opts.update(kw)
    return ctk.CTkEntry(master, **opts)


def hoverable_card(master, **kw):
    opts = dict(fg_color=GLASS, corner_radius=RADIUS_CARD, border_width=1,
                border_color=GLASS_BORDER)
    opts.update(kw)
    card = ctk.CTkFrame(master, **opts)
    card.bind("<Enter>", lambda _e: card.configure(fg_color=GLASS_HOVER))
    card.bind("<Leave>", lambda _e: card.configure(fg_color=opts["fg_color"]))
    return card


def status_badge(master, kind, text=None, font=None):
    colors = {"ok": (GREEN, GREEN_DIM), "warn": (AMBER, AMBER_DIM),
              "error": (RED_HOVER, RED_DIM), "info": (BLUE_HOVER, BLUE_DIM)}
    fg, bg = colors.get(kind, colors["info"])
    return ctk.CTkLabel(master, text=f" {text or kind.upper()} ", fg_color=bg,
                        text_color=fg, corner_radius=RADIUS_CHIP, font=font,
                        height=22)


def ping_kind(ms):
    if ms is None:
        return "error"
    if ms < 80:
        return "ok"
    if ms < 200:
        return "warn"
    return "error"


_LOGO_CACHE = {}


def logo(size=(36, 36), name="emblem.png"):
    """CTkImage of the VoxelSpire mark from the assets folder (cached)."""
    key = (tuple(size), name)
    if key not in _LOGO_CACHE:
        image = Image.open(ASSETS / name)
        _LOGO_CACHE[key] = ctk.CTkImage(light_image=image, dark_image=image,
                                       size=size)
    return _LOGO_CACHE[key]


# ---------------------------------------------------------------- drawing
def hex_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def paint_gradient(canvas, width, height, top, bottom):
    if width <= 1 or height <= 1:
        return
    r1, g1, b1 = hex_rgb(top)
    r2, g2, b2 = hex_rgb(bottom)
    for y in range(height):
        t = y / max(height - 1, 1)
        color = "#%02x%02x%02x" % (round(r1 + (r2 - r1) * t),
                                  round(g1 + (g2 - g1) * t),
                                  round(b1 + (b2 - b1) * t))
        canvas.create_line(0, y, width, y, fill=color)


def blend(c1, c2, t):
    r1, g1, b1 = hex_rgb(c1)
    r2, g2, b2 = hex_rgb(c2)
    return "#%02x%02x%02x" % (round(r1 + (r2 - r1) * t),
                             round(g1 + (g2 - g1) * t),
                             round(b1 + (b2 - b1) * t))


def _sample_stops(stops, t):
    for (p1, c1), (p2, c2) in zip(stops, stops[1:]):
        if t <= p2:
            span = max(p2 - p1, 1e-6)
            return blend(c1, c2, min(1, max(0, (t - p1) / span)))
    return stops[-1][1]


def paint_stops(canvas, width, height, stops, bands=120):
    """Vertical gradient across many color stops (100+ shades)."""
    if width <= 1 or height <= 1:
        return
    stops = sorted(stops)
    band_h = max(1, math.ceil(height / bands))
    for index in range(bands):
        y = index * band_h
        if y >= height:
            break
        canvas.create_rectangle(0, y, width, min(height, y + band_h),
                                fill=_sample_stops(stops, index / max(bands - 1, 1)),
                                outline="")


def _glow(canvas, cx, cy, radius, color, rings=9):
    for i in range(rings, 0, -1):
        t = i / rings
        rr = radius * t
        canvas.create_oval(cx - rr, cy - rr, cx + rr, cy + rr,
                           fill=blend("#05050a", color, 0.05 + 0.22 * (1 - t)),
                           outline="")


def hero_stops(phase=0.0):
    wave = math.sin(phase) * 0.05
    return [
        (0.00, "#05050a"),
        (0.20, "#0a1430"),
        (0.38 + wave, "#0d2350"),
        (0.55, "#13376e"),
        (0.70, "#173566"),
        (0.82 - wave, "#2a1244"),
        (0.92, "#1f1128"),
        (1.00, "#06060a"),
    ]


def hero_shade(t, phase=0.0):
    """Color of the hero gradient at vertical fraction t (0..1)."""
    return _sample_stops(hero_stops(phase), min(1.0, max(0.0, t)))


_HERO_CACHE = {}


def render_hero_image(width, height, phase=0.0):
    """Render the animated hero to one Pillow image (fast single canvas item)."""
    from PIL import ImageFilter

    key = (width // 8, height // 8, round(phase, 1))
    cached = _HERO_CACHE.get(key)
    if cached is not None:
        return cached
    w, h = max(width, 8), max(height, 8)
    stops = hero_stops(phase)
    image = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(image)
    bands = 120
    band_h = max(1, math.ceil(h / bands))
    for index in range(bands):
        y = index * band_h
        if y >= h:
            break
        draw.rectangle([0, y, w, min(h, y + band_h)],
                       fill=_sample_stops(stops, index / max(bands - 1, 1)))

    def aurora(cx, cy, radius, color):
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        r, g, b = hex_rgb(color)
        gd.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                   fill=(r, g, b, 90))
        glow = glow.filter(ImageFilter.GaussianBlur(radius * 0.45))
        return Image.alpha_composite(image.convert("RGBA"), glow).convert("RGB")

    image = aurora(w * (0.74 + 0.03 * math.sin(phase)), h * 0.30,
                   min(w, h) * 0.34, BLUE)
    image = aurora(w * (0.16 + 0.03 * math.cos(phase * 0.8)), h * 0.66,
                   min(w, h) * 0.28, RED)
    draw = ImageDraw.Draw(image)

    rnd = random.Random(7)
    for index in range(70):
        x, y = rnd.randrange(w), rnd.randrange(max(h * 2 // 3, 2))
        base = rnd.choice((1, 1, 2))
        twinkle = 0.5 + 0.5 * math.sin(phase * 1.5 + index)
        shade = blend("#141C33", "#5C6E9E", twinkle)
        size = base + (1 if twinkle > 0.75 else 0)
        draw.rectangle([x, y, x + size, y + size], fill=shade)

    cx, cy, radius = w * 0.82, h * 0.26, max(14, min(26, w // 40))
    cell = max(3, radius // 4)
    pattern = ("..####..", ".######.", "########", "########",
               "########", "########", ".######.", "..####..")
    ox, oy = int(cx - cell * 4), int(cy - cell * 4)
    for row, line in enumerate(pattern):
        for col, char in enumerate(line):
            if char == "#":
                draw.rectangle([ox + col * cell, oy + row * cell,
                                ox + (col + 1) * cell, oy + (row + 1) * cell],
                               fill="#dfe9ff")

    for level, color, step in ((0.74, "#0A1122", 0.14), (0.66, "#0B1529", 0.2),
                               (0.58, "#0C1830", 0.27)):
        block = max(8, int(w * step))
        x, index = 0, 0
        while x < w:
            stair = ((index * 5) % 4) * h * 0.025
            draw.rectangle([x, h * level - stair, x + block, h], fill=color)
            x += block
            index += 1
    draw.rectangle([0, int(0.82 * h), w, h], fill="#070b16")
    for tx, scale in ((w * 0.12, 1.0), (w * 0.24, 0.7), (w * 0.7, 0.8)):
        ty = 0.82 * h
        trunk = max(3, 4 * scale)
        draw.rectangle([tx, ty - 18 * scale, tx + trunk, ty], fill="#0b0f18")
        draw.rectangle([tx - 10 * scale, ty - 34 * scale,
                        tx + trunk + 10 * scale, ty - 16 * scale], fill="#0d1424")
        draw.rectangle([tx - 6 * scale, ty - 42 * scale,
                        tx + trunk + 6 * scale, ty - 30 * scale], fill="#0e1729")

    _HERO_CACHE[key] = image
    return image


def paint_hero(canvas, width, height, phase=0.0):
    """Animated multi-shade night sky with aurora glows, moon and blocky hills."""
    canvas.delete("all")
    paint_stops(canvas, width, height, hero_stops(phase), bands=120)

    # aurora glows drifting slowly with the phase
    _glow(canvas, width * (0.74 + 0.03 * math.sin(phase)), height * 0.30,
          min(width, height) * 0.38, BLUE)
    _glow(canvas, width * (0.16 + 0.03 * math.cos(phase * 0.8)), height * 0.66,
          min(width, height) * 0.30, RED)

    rnd = random.Random(7)
    for index in range(70):
        x, y = rnd.randrange(width), rnd.randrange(max(height * 2 // 3, 2))
        base = rnd.choice((1, 1, 2))
        twinkle = 0.5 + 0.5 * math.sin(phase * 1.5 + index)
        shade = blend("#141C33", "#5C6E9E", twinkle)
        size = base + (1 if twinkle > 0.75 else 0)
        canvas.create_rectangle(x, y, x + size, y + size, fill=shade, outline="")

    # pixel moon
    cx, cy, radius = width * 0.82, height * 0.26, max(14, min(26, width // 40))
    _glow(canvas, cx, cy, radius * 6, "#7fa7ff")
    cell = max(3, radius // 4)
    pattern = ("..####..", ".######.", "########", "########",
               "########", "########", ".######.", "..####..")
    ox, oy = cx - cell * 4, cy - cell * 4
    for row, line in enumerate(pattern):
        for col, char in enumerate(line):
            if char == "#":
                canvas.create_rectangle(ox + col * cell, oy + row * cell,
                                        ox + (col + 1) * cell, oy + (row + 1) * cell,
                                        fill="#dfe9ff", outline="")

    # three stepped blocky ridges
    for level, color, step in ((0.74, "#0A1122", 0.14), (0.66, "#0B1529", 0.2),
                               (0.58, "#0C1830", 0.27)):
        _stepped_ridge(canvas, width, height, level, color, step)
    canvas.create_rectangle(0, 0.82 * height, width, height, fill="#070b16", outline="")
    # blocky trees
    for tx, scale in ((width * 0.12, 1.0), (width * 0.24, 0.7), (width * 0.7, 0.8)):
        ty = 0.82 * height
        trunk = max(3, 4 * scale)
        canvas.create_rectangle(tx, ty - 18 * scale, tx + trunk, ty, fill="#0b0f18", outline="")
        canvas.create_rectangle(tx - 10 * scale, ty - 34 * scale, tx + trunk + 10 * scale,
                                ty - 16 * scale, fill="#0d1424", outline="")
        canvas.create_rectangle(tx - 6 * scale, ty - 42 * scale, tx + trunk + 6 * scale,
                                ty - 30 * scale, fill="#0e1729", outline="")


def _stepped_ridge(canvas, width, height, level, color, step):
    block = max(8, int(width * step))
    base = height * level
    x, index = 0, 0
    while x < width:
        stair = ((index * 5) % 4) * height * 0.025
        canvas.create_rectangle(x, base - stair, x + block, height,
                                fill=color, outline="")
        x += block
        index += 1


def draw_logo(canvas, x, y, size):
    """Fallback pixel mark: red tile with a white V and an electric-blue corner."""
    canvas.create_rectangle(x, y, x + size, y + size, fill=RED, outline="")
    canvas.create_text(x + size / 2, y + size / 2 - 1, text="V", fill="white",
                       font=("Segoe UI", int(size * 0.55), "bold"))
    corner = size // 4
    canvas.create_rectangle(x + size - corner, y + size - corner, x + size, y + size,
                            fill=BLUE, outline="")


CUBE_PALETTES = {
    "grass": ("#7AC74F", "#7A5230", "#553A20"),
    "stone": ("#A5A5AB", "#7D7D84", "#5F5F66"),
    "diamond": ("#7DE8DD", "#2FA89E", "#1F7C74"),
    "gold": ("#F2CF62", "#C9A233", "#9A7A20"),
    "dirt": ("#A1724A", "#7D5535", "#5C3D24"),
    "redstone": ("#FF6259", "#A3201C", "#741512"),
    "emerald": ("#6EE7A8", "#2E9E63", "#1E6E45"),
}


def draw_cube(canvas, cx, cy, size, kind="grass", seed=0):
    """Isometric Minecraft-style block with pixel speckle and edge highlight."""
    top, side, dark = CUBE_PALETTES.get(kind, CUBE_PALETTES["stone"])
    half, quarter = size / 2, size / 4
    canvas.create_polygon(cx, cy, cx + half, cy + quarter, cx, cy + half,
                          cx - half, cy + quarter, fill=top, outline="")
    canvas.create_polygon(cx - half, cy + quarter, cx, cy + half, cx, cy + size,
                          cx - half, cy + quarter + half, fill=side, outline="")
    canvas.create_polygon(cx + half, cy + quarter, cx, cy + half, cx, cy + size,
                          cx + half, cy + quarter + half, fill=dark, outline="")

    rnd = random.Random(seed)
    speck = max(1.0, size * 0.09)
    for _ in range(4):  # top-face speckles
        px = cx + (rnd.random() - 0.5) * size * 0.55
        py = cy + abs(px - cx) * 0.5 + rnd.random() * size * 0.2
        canvas.create_rectangle(px, py, px + speck, py + speck,
                                fill=blend(top, "#000000", 0.18), outline="")
    for _ in range(2):  # left-face speckles
        px = cx - half + rnd.random() * half * 0.8
        py = cy + quarter + abs(px - cx) * 0.5 + rnd.random() * size * 0.4
        canvas.create_rectangle(px, py, px + speck, py + speck,
                                fill=blend(side, "#000000", 0.18), outline="")
    canvas.create_line(cx - half, cy + quarter, cx, cy + half,
                       fill=blend(top, "#FFFFFF", 0.3))
    canvas.create_line(cx, cy + half, cx + half, cy + quarter,
                       fill=blend(top, "#000000", 0.25))
