"""Visual identity for VoidSide: palette, fonts and canvas painting."""
import math
import random
import tkinter as tk
from pathlib import Path

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parent / "assets"

# ---------------------------------------------------------------- palette
BG = "#0B0B1E"          # near-black app background
SIDEBAR = "#060608"     # thin black rail
SURFACE = "#141418"     # cards
SURFACE_2 = "#1C1C22"   # inputs / raised panels
BORDER = "#2A2A32"
TEXT = "#F2F2F5"
MUTED = "#9B9BA5"

GLASS = "#151A27"        # card surface: blends with the gradient like frosted glass
GLASS_BORDER = "#2B3348"

RED = "#FF3B30"         # fiery red (primary actions)
RED_HOVER = "#FF5C53"
RED_GLOW = "#5E1815"    # halo behind the play button
RED_DIM = "#2E1311"
BLUE = "#3B82F6"        # electric blue (selection / interactive)
BLUE_HOVER = "#60A5FA"
BLUE_DIM = "#122546"

FONT = "Segoe UI"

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
        image = Image.new("RGBA", size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        try:
            font = ImageFont.truetype(str(ICON_FONT_FILE), int(size[1] * 1.15))
        except OSError:
            font = ImageFont.load_default()
        left, top, right, bottom = draw.textbbox((0, 0), glyph, font=font)
        draw.text(((size[0] - (right - left)) / 2 - left,
                   (size[1] - (bottom - top)) / 2 - top), glyph, font=font, fill=color)
        _ICON_CACHE[key] = ctk.CTkImage(light_image=image, dark_image=image, size=size)
    return _ICON_CACHE[key]


def fonts():
    return {
        "hero": ctk.CTkFont(FONT, 34, "bold"),
        "h1": ctk.CTkFont(FONT, 20, "bold"),
        "h2": ctk.CTkFont(FONT, 14, "bold"),
        "body": ctk.CTkFont(FONT, 12),
        "small": ctk.CTkFont(FONT, 10),
        "tiny": ctk.CTkFont(FONT, 9, "bold"),
        "icon": ctk.CTkFont(ICON_FONT, 19),
        "mono": ctk.CTkFont("Consolas", 10),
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


_LOGO_CACHE = {}


def logo(size=(36, 36), name="emblem.png"):
    """CTkImage of the VoidSide mark from the assets folder (cached)."""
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
    for _ in range(70):
        x, y = rnd.randrange(width), rnd.randrange(max(height * 2 // 3, 2))
        size = rnd.choice((1, 1, 2))
        shade = rnd.choice(("#1c2a47", "#2a3d66", "#3d548a", "#4f6aa5"))
        canvas.create_rectangle(x, y, x + size, y + size, fill=shade, outline="")

    # glowing moon
    cx, cy, radius = width * 0.82, height * 0.26, max(14, min(26, width // 40))
    _glow(canvas, cx, cy, radius * 6, "#7fa7ff")
    canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius,
                       fill="#dfe9ff", outline="")

    # layered blocky silhouettes
    layers = [(0, 0.72, "#0a1122"), (0.28, 0.64, "#0b1529"), (0.55, 0.70, "#0a1122"),
              (0.78, 0.60, "#0c1830")]
    for start, level, color in layers:
        x = start * width
        canvas.create_rectangle(x, level * height, width, height, fill=color, outline="")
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
    """Simple isometric Minecraft-style block on a canvas."""
    top, side, dark = CUBE_PALETTES.get(kind, CUBE_PALETTES["stone"])
    half, quarter = size / 2, size / 4
    canvas.create_polygon(cx, cy, cx + half, cy + quarter, cx, cy + half,
                          cx - half, cy + quarter, fill=top, outline="")
    canvas.create_polygon(cx - half, cy + quarter, cx, cy + half, cx, cy + size,
                          cx - half, cy + quarter + half, fill=side, outline="")
    canvas.create_polygon(cx + half, cy + quarter, cx, cy + half, cx, cy + size,
                          cx + half, cy + quarter + half, fill=dark, outline="")
