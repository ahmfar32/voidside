"""Explain the most recent Minecraft crash in plain language."""
import re
from pathlib import Path

RULES = [
    {"pattern": r"OutOfMemoryError|Java heap space",
     "title": "The game ran out of memory",
     "advice": "Increase the RAM slider in Settings (6-8 GB is plenty) and try again.",
     "kind": "ram"},
    {"pattern": r"UnsupportedClassVersionError",
     "title": "Java is too old for this version",
     "advice": "Open Settings and download the Java version this game needs.",
     "kind": "java"},
    {"pattern": r"Mixin apply failed|MixinTransformerError|mixin.*failed",
     "title": "A mod failed to load",
     "advice": "One of the installed mods does not match this game version. "
               "Disable the most recently added mod and try again.",
     "kind": "mods"},
    {"pattern": r"Missing or unsupported mandatory dependencies|requires .* which is missing",
     "title": "A mod is missing a dependency",
     "advice": "Install the required dependency from the Mods page (often Fabric API).",
     "kind": "mods"},
    {"pattern": r"Duplicate mods|Found duplicate",
     "title": "Two copies of the same mod",
     "advice": "You have more than one version of a mod installed. Keep only the newest.",
     "kind": "mods"},
    {"pattern": r"NoSuchMethodError|NoClassDefFoundError|IncompatibleClassChangeError",
     "title": "A mod or library does not match this version",
     "advice": "Remove mods that were built for another Minecraft version.",
     "kind": "mods"},
    {"pattern": r"Unrecognized VM option|Could not create the Java Virtual Machine",
     "title": "Java does not accept the launch options",
     "advice": "Update Java from Settings and launch again.",
     "kind": "java"},
    {"pattern": r"Pixel format not accelerated|GLFW error|OpenGL error|Failed to create window",
     "title": "Graphics driver problem",
     "advice": "Update your GPU driver or lower the game's graphics settings.",
     "kind": "gpu"},
    {"pattern": r"Only one quick play option",
     "title": "Launcher argument conflict",
     "advice": "Update the launcher - this was a launcher bug that is already fixed.",
     "kind": "other"},
]


def latest_report(game_dir, since=None):
    """Newest crash report or latest.log, optionally changed after `since`."""
    game_dir = Path(game_dir)
    candidates = []
    for folder, pattern in (("crash-reports", "*.txt"), ("logs", "latest.log")):
        path = game_dir / folder
        if path.is_dir():
            candidates += [p for p in path.glob(pattern) if p.is_file()]
    if since is not None:
        candidates = [p for p in candidates if p.stat().st_mtime >= since]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


def diagnose(game_dir, since=None):
    """Return {title, advice, kind, report} for the newest crash, or None."""
    report = latest_report(game_dir, since)
    if report is None:
        return None
    try:
        text = report.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    for rule in RULES:
        if re.search(rule["pattern"], text, re.IGNORECASE):
            return {"title": rule["title"], "advice": rule["advice"],
                    "kind": rule["kind"], "report": report}
    return {"title": "The game crashed", "advice": "Open the console log to see the details.",
            "kind": "other", "report": report}
