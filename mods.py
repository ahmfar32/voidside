"""Local mod management, Modrinth downloads and Fabric installation."""
import json
import re
import shutil
import urllib.parse
import urllib.request
from pathlib import Path

import core

USER_AGENT = "VoidSide-Launcher/1.0"
MODRINTH = "https://api.modrinth.com/v2"
FABRIC_META = "https://meta.fabricmc.net/v2"
SYNC_MANIFEST = ".voidside-modlist.json"


# ---------------------------------------------------------------- local
def mods_dir(game_dir):
    path = Path(game_dir) / "mods"
    path.mkdir(parents=True, exist_ok=True)
    return path


def instance_mods_dir(root, version_id):
    """Per-version mods folder, so switching versions keeps each mod set."""
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", version_id or "default")
    path = Path(root) / "mods" / safe
    path.mkdir(parents=True, exist_ok=True)
    return path


def list_mods(folder):
    folder = Path(folder)
    if not folder.is_dir():
        return []
    mods = []
    for file in folder.iterdir():
        if not file.is_file() or not file.name.endswith((".jar", ".jar.disabled")):
            continue
        enabled = file.name.endswith(".jar")
        mods.append({"path": file, "enabled": enabled, "size": file.stat().st_size,
                     "name": file.name if enabled else file.name[:-len(".disabled")]})
    return sorted(mods, key=lambda m: m["name"].lower())


def toggle_mod(path):
    path = Path(path)
    if path.name.endswith(".disabled"):
        path.rename(path.with_name(path.name[:-len(".disabled")]))
    else:
        path.rename(path.with_name(path.name + ".disabled"))


def delete_mod(path):
    Path(path).unlink(missing_ok=True)


def add_files(paths, folder):
    target = Path(folder)
    target.mkdir(parents=True, exist_ok=True)
    added = []
    for src in paths:
        src = Path(src)
        if not src.is_file():
            continue
        dest = target / src.name
        shutil.copy2(src, dest)
        added.append(dest)
    return added


def migrate_shared_mods(root, version_id, game_dir):
    """Move the old shared mods into the selected version once."""
    marker = Path(root) / "mods" / ".migrated"
    shared = Path(game_dir) / "mods"
    if marker.exists() or not shared.is_dir():
        return 0
    target = instance_mods_dir(root, version_id)
    moved = 0
    for file in shared.iterdir():
        if file.is_file() and file.name != SYNC_MANIFEST:
            try:
                shutil.move(str(file), target / file.name)
                moved += 1
            except OSError:
                pass
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("1", encoding="utf-8")
    return moved


def sync_to_game(root, version_id, game_dir):
    """Copy this version's enabled mods into the game folder before launch."""
    instance = instance_mods_dir(root, version_id)
    target = Path(game_dir) / "mods"
    target.mkdir(parents=True, exist_ok=True)
    manifest = target / SYNC_MANIFEST
    try:
        previous = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        previous = []
    wanted = {}
    for file in instance.iterdir():
        if file.is_file() and file.name.endswith(".jar"):
            wanted[file.name] = file
    for name in previous:
        if name not in wanted:
            (target / name).unlink(missing_ok=True)
    for name, src in wanted.items():
        dest = target / name
        if not dest.exists() or dest.stat().st_size != src.stat().st_size:
            shutil.copy2(src, dest)
    manifest.write_text(json.dumps(sorted(wanted)), encoding="utf-8")
    return len(wanted)


# ---------------------------------------------------------------- Modrinth
def _get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def mc_version_from(version_id):
    """Extract the Minecraft version from ids like 'fabric-loader-0.16.9-1.21.4'."""
    matches = re.findall(r"\d+\.\d+(?:\.\d+)?", version_id or "")
    return matches[-1] if matches else (version_id or "")


def search_mods(query, mc_version, loader, limit=8, project_type="mod", index="relevance"):
    facets = [[f"project_type:{project_type}"]]
    if mc_version:
        facets.append([f"versions:{mc_version}"])
    if loader and project_type in ("mod", "modpack"):
        facets.append([f"categories:{loader}"])
    params = urllib.parse.urlencode({"query": query, "limit": limit,
                                    "facets": json.dumps(facets),
                                    "index": index})
    return _get_json(f"{MODRINTH}/search?{params}").get("hits", [])


INSTALL_DIRS = {"mod": "mods", "resourcepack": "resourcepacks", "shader": "shaderpacks",
                "datapack": "datapacks"}
OPTIMIZATION_MODS = ["fabric-api", "sodium", "lithium", "ferrite-core", "entityculling"]


def _save_version_file(version, folder, progress):
    files = version.get("files") or []
    primary = next((f for f in files if f.get("primary")), files[0] if files else None)
    if not primary:
        raise core.LauncherError("This project has no downloadable file")
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / primary["filename"]
    core.download(primary["url"], dest, primary.get("hashes", {}).get("sha1"), progress)
    return dest


def install_modrinth(project_id, mc_version, loader, game_dir, progress=None, kind="mod",
                     with_dependencies=True, seen=None, depth=0, mods_target=None):
    if kind in ("mod", "modpack") and loader:
        loaders = [loader]
    elif kind == "datapack":
        loaders = ["datapack"]
    else:
        loaders = ["minecraft"]
    params = urllib.parse.urlencode({
        "game_versions": json.dumps([mc_version]) if mc_version else "[]",
        "loaders": json.dumps(loaders)})
    versions = _get_json(f"{MODRINTH}/project/{project_id}/version?{params}")
    if not versions:
        raise core.LauncherError("No file for this Minecraft version / loader")
    chosen = versions[0]
    if kind == "mod" and mods_target:
        folder = Path(mods_target)
    else:
        folder = Path(game_dir) / INSTALL_DIRS.get(kind, "mods")
    dest = _save_version_file(chosen, folder, progress)
    if with_dependencies and kind == "mod":
        _install_dependencies(chosen, mc_version, loader, game_dir, progress,
                              seen if seen is not None else {project_id}, depth,
                              mods_target)
    return dest


def _install_dependencies(version, mc_version, loader, game_dir, progress, seen, depth,
                          mods_target=None):
    """Install required Modrinth dependencies (bounded to avoid loops)."""
    if depth >= 2:
        return
    folder = Path(mods_target) if mods_target else Path(game_dir) / "mods"
    for dep in version.get("dependencies", []):
        if dep.get("dependency_type") != "required":
            continue
        project = dep.get("project_id")
        if not project or project in seen:
            continue
        seen.add(project)
        try:
            if dep.get("version_id"):
                dep_version = _get_json(f"{MODRINTH}/version/{dep['version_id']}")
                _save_version_file(dep_version, folder, progress)
            else:
                install_modrinth(project, mc_version, loader, game_dir, progress,
                                 "mod", True, seen, depth + 1, mods_target)
        except core.LauncherError:
            continue


def install_optimization_pack(mc_version, loader, game_dir, progress=None, log=print,
                              mods_target=None):
    """Install the usual FPS mods; skips ones without a compatible file."""
    installed, failed = [], []
    for slug in OPTIMIZATION_MODS:
        try:
            dest = install_modrinth(slug, mc_version, loader, game_dir, progress,
                                    mods_target=mods_target)
            installed.append(dest.name)
            log(f"Installed {dest.name}")
        except Exception as exc:
            failed.append(slug)
            log(f"Skipped {slug}: {exc}")
    return installed, failed


# ---------------------------------------------------------------- Fabric
def install_fabric(mc_version, root):
    """Save the Fabric loader profile as a local version. Returns a version entry."""
    loaders = _get_json(f"{FABRIC_META}/versions/loader/{mc_version}")
    if not loaders:
        raise core.LauncherError(f"Fabric has no loader for {mc_version}")
    chosen = next((l for l in loaders if l.get("loader", {}).get("stable")), loaders[0])
    loader_version = chosen["loader"]["version"]
    profile = _get_json(
        f"{FABRIC_META}/versions/loader/{mc_version}/{loader_version}/profile/json")
    vid = profile["id"]
    target = Path(root) / "versions" / vid / f"{vid}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(profile), encoding="utf-8")
    return {"id": vid, "type": "custom", "url": None}
