"""VoxelSpire-only features and exclusive mod pack for launcher users."""
import json
import urllib.parse
import urllib.request

import mods
import skins

SKIN_SERVER = "https://voidside-skins.ahmed-loka1412.workers.dev"

# Exclusive mod bundle hosted on Modrinth; available only through VoxelSpire.
VOXEL_PACK = [
    ("fabric-api", "Foundation"),
    ("sodium", "Rendering"),
    ("lithium", "Performance"),
    ("ferrite-core", "Memory"),
    ("entityculling", "Entities"),
    ("customskinloader", "VoxelSkins"),
]


def pack_status(folder):
    """Return [(slug, present)] for the VoxelSpire pack."""
    names = {item["name"].lower() for item in mods.list_mods(folder)}
    return [(slug, any(slug.replace("-", "") in name.replace("-", "")
                       for name in names)) for slug, _ in VOXEL_PACK]


def install_pack(mc_version, game_dir, mod_folder, progress=None, log=print):
    """Install the VoxelSpire pack (skips already installed mods)."""
    installed, skipped, failed = [], [], []
    for slug, role in VOXEL_PACK:
        if any(slug.replace("-", "") in item["name"].lower().replace("-", "")
               for item in mods.list_mods(mod_folder)):
            skipped.append(slug)
            continue
        try:
            dest = mods.install_modrinth(slug, mc_version, "fabric", game_dir,
                                        progress, mods_target=mod_folder)
            installed.append(dest.name)
            log(f"[VoxelSpire] {role}: {dest.name}")
        except Exception as exc:
            failed.append(slug)
            log(f"[VoxelSpire] Skipped {slug}: {exc}")
    return installed, skipped, failed


def enable_exclusive(app):
    """Activate launcher-only features on the user's installation."""
    game_dir = app.game_dir_var.get()
    skins.configure_provider(game_dir, SKIN_SERVER)
    if hasattr(app, "skin_server_var"):
        app.skin_server_var.set(SKIN_SERVER)
    return True
