"""VoxelSpire-only features and exclusive mod pack for launcher users."""
import json
import shutil
import urllib.parse
import urllib.request
from pathlib import Path

import core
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

SHADER_ASSETS = Path(__file__).resolve().parent / "assets" / "voxelspire-lite"


def install_lite_shader(mc_version, game_dir, mod_folder, progress=None, log=print):
    """Install Iris Shaders + VoxelSpire Lite shaderpack/resource pack."""
    results = []
    try:
        jar = mods.install_modrinth("iris", mc_version, "fabric", game_dir,
                                   progress, mods_target=mod_folder)
        results.append(jar.name)
        log(f"[VoxelSpire] Shader loader: {jar.name}")
    except Exception as exc:
        log(f"[VoxelSpire] Iris unavailable for {mc_version}: {exc}")

    rp_dest = Path(game_dir) / "resourcepacks" / "VoxelSpireLite.zip"
    if SHADER_ASSETS.is_dir() and not rp_dest.exists():
        import zipfile
        rp_dest.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(rp_dest, "w", zipfile.ZIP_DEFLATED) as archive:
            for file in SHADER_ASSETS.rglob("*"):
                if file.is_file() and "shaderpacks" not in file.parts:
                    archive.write(file, file.relative_to(SHADER_ASSETS))
        results.append(rp_dest.name)

    sp_src = SHADER_ASSETS / "shaderpacks" / "VoxelSpireLite"
    sp_dest = Path(game_dir) / "shaderpacks" / "VoxelSpireLite"
    if sp_src.is_dir():
        sp_dest.parent.mkdir(parents=True, exist_ok=True)
        if sp_dest.exists():
            shutil.rmtree(sp_dest, ignore_errors=True)
        shutil.copytree(sp_src, sp_dest, dirs_exist_ok=True)
        results.append(sp_dest.name)
    return results


def enable_exclusive(app):
    """Activate launcher-only features on the user's installation."""
    game_dir = app.game_dir_var.get()
    skins.configure_provider(game_dir, SKIN_SERVER)
    if hasattr(app, "skin_server_var"):
        app.skin_server_var.set(SKIN_SERVER)
    return True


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
