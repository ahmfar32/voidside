"""Minecraft version resolution, downloading and launching."""
import hashlib
import http.client
import json
import os
import platform
import subprocess
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

try:
    import db_cache as _db_mod
    _DB_CACHE = None  # lazily initialised per root

    def _get_cache(root):
        global _DB_CACHE
        if _DB_CACHE is None:
            _DB_CACHE = _db_mod.MetaCache(root)
        return _DB_CACHE
except ImportError:
    _get_cache = None

VERSION_MANIFEST = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
RESOURCES = "https://resources.download.minecraft.net"


class LauncherError(Exception):
    pass


# ---------------------------------------------------------------- helpers
def os_name():
    return {"Windows": "windows", "Darwin": "osx"}.get(platform.system(), "linux")


def os_arch():
    machine = platform.machine().lower()
    if machine in ("x86", "i386", "i686"):
        return "x86"
    if machine in ("arm64", "aarch64"):
        return "arm64"
    return "x86_64"


def http_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "VoxelSpire/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def file_sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest, sha1=None, progress=None, size=None, retries=4):
    """Download url to dest; skip when the existing file already matches.

    A known ``size`` is checked first because hashing large jars on every
    launch is slow; the sha1 check remains as a fallback. Transient network
    errors are retried a few times.
    """
    dest = Path(dest)
    if dest.exists():
        if size is not None and dest.stat().st_size == size:
            return
        if size is None and sha1 and file_sha1(dest) == sha1:
            return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    last_error = None
    for attempt in range(retries):
        try:
            _download_once(url, tmp, progress)
            if sha1 and file_sha1(tmp) != sha1:
                tmp.unlink(missing_ok=True)
                raise LauncherError(f"Checksum mismatch for {dest.name}")
            tmp.replace(dest)
            return
        except LauncherError:
            raise
        except (OSError, http.client.HTTPException) as exc:
            last_error = exc
            tmp.unlink(missing_ok=True)
            if attempt + 1 < retries:
                time.sleep(1 + attempt)
    raise LauncherError(f"Download failed for {dest.name} after {retries} attempts. Check your internet connection. ({last_error})")


def _download_once(url, tmp, progress):
    req = urllib.request.Request(url, headers={"User-Agent": "VoxelSpire/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)


def rule_allows(rules, features=None):
    """Evaluate Mojang rule lists for the current OS and feature flags."""
    if not rules:
        return True
    features = features or {}
    allowed = False
    for rule in rules:
        action = rule.get("action") == "allow"
        cond = rule.get("os") or {}
        if cond:
            name = cond.get("name")
            if name and name != os_name():
                continue
            arch = cond.get("arch")
            if arch and arch != os_arch():
                continue
            if cond.get("version"):  # regex on OS version: too rare to matter
                continue
        wanted = rule.get("features")
        if wanted and any(features.get(key, False) != value
                          for key, value in wanted.items()):
            continue
        allowed = action
    return allowed


def substitute(value, variables):
    for key, val in variables.items():
        value = value.replace("${" + key + "}", str(val))
    return value


def expand_args(args, variables, features=None):
    """Expand modern 'arguments' entries (strings or rule-guarded dicts)."""
    out = []
    for arg in args:
        if isinstance(arg, str):
            out.append(substitute(arg, variables))
        elif isinstance(arg, dict) and rule_allows(arg.get("rules"), features):
            value = arg.get("value")
            items = value if isinstance(value, list) else [value]
            out.extend(substitute(v, variables) for v in items)
    return out


# ---------------------------------------------------------------- versions
def fetch_version_manifest(cache_path=None, max_age=21600, force=False):
    """Version manifest, served from a local cache when it is still fresh."""
    if cache_path and not force:
        cache = Path(cache_path)
        try:
            if cache.exists() and time.time() - cache.stat().st_mtime < max_age:
                return json.loads(cache.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    data = http_json(VERSION_MANIFEST)
    if cache_path:
        cache = Path(cache_path)
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(data), encoding="utf-8")
    return data


def version_data(entry, root):
    """Return the version JSON, using a cached copy when available."""
    vid = entry["id"]
    cache = Path(root) / "versions" / vid / f"{vid}.json"
    if cache.exists():
        try:
            return json.loads(cache.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    data = http_json(entry["url"])
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(data), encoding="utf-8")
    return data


def _inherits(data, root, seen=None):
    parent_id = data.get("inheritsFrom")
    if not parent_id:
        return data
    seen = seen or set()
    if parent_id in seen:
        raise LauncherError("Circular inheritsFrom")
    seen.add(parent_id)
    parent_file = Path(root) / "versions" / parent_id / f"{parent_id}.json"
    if parent_file.exists():
        parent = json.loads(parent_file.read_text(encoding="utf-8"))
    else:
        manifest = fetch_version_manifest()
        entry = next((v for v in manifest["versions"] if v["id"] == parent_id), None)
        if not entry:
            raise LauncherError(f"Missing parent version {parent_id}")
        parent = version_data(entry, root)
    parent = _inherits(parent, root, seen)
    merged = dict(parent)
    for key, value in data.items():
        if key in ("libraries",) and value:
            merged[key] = parent.get(key, []) + value
        elif key == "arguments" and value:
            args = dict(parent.get("arguments", {}))
            for k, v in value.items():
                args[k] = args.get(k, []) + v
            merged["arguments"] = args
        else:
            merged[key] = value
    return merged


def required_java(data, root):
    """Java major needed by a version, following inheritsFrom parents."""
    resolved = _inherits(data, root)
    return resolved.get("javaVersion", {}).get("majorVersion", 8)


def maven_library(lib):
    """Resolve Maven-style library entries (Fabric, Quilt, Forge).

    Returns (relative_path, url) or None. Example name:
    'net.fabricmc:fabric-loader:0.20.1'.
    """
    name, base = lib.get("name"), lib.get("url")
    if not name or not base:
        return None
    parts = name.split(":")
    if len(parts) < 3:
        return None
    group, artifact, version = parts[0], parts[1], parts[2]
    classifier = parts[3] if len(parts) > 3 else None
    ext = "jar"
    if "@" in version:
        version, ext = version.split("@", 1)
    filename = f"{artifact}-{version}"
    if classifier:
        filename += f"-{classifier}"
    filename += f".{ext}"
    path = Path(*group.split(".")) / artifact / version / filename
    return path, base.rstrip("/") + "/" + path.as_posix()


def prepare_version(data, root, progress=None, log=print):
    """Download the client jar, libraries, natives and assets. Returns a context."""
    root = Path(root)
    vid = data["id"]
    data = _inherits(data, root)
    libs_dir = root / "libraries"
    natives_dir = root / "versions" / vid / "natives"
    natives_dir.mkdir(parents=True, exist_ok=True)

    # libraries (downloaded in parallel)
    classpath = []
    natives = []
    tasks = []
    for lib in data.get("libraries", []):
        if not rule_allows(lib.get("rules")):
            continue
        downloads = lib.get("downloads", {})
        artifact = downloads.get("artifact")
        if artifact:
            path = libs_dir / artifact["path"]
            classpath.append(path)
            tasks.append((artifact["url"], path, artifact.get("sha1"), artifact.get("size")))
        elif lib.get("name") and lib.get("url"):
            maven = maven_library(lib)
            if maven:
                relative, url = maven
                path = libs_dir / relative
                classpath.append(path)
                tasks.append((url, path, None, None))
        native_key = (lib.get("natives") or {}).get(os_name())
        if native_key:
            classifier = native_key.replace("${arch}", "64" if os_arch() != "x86" else "32")
            native_art = downloads.get("classifiers", {}).get(classifier)
            if native_art:
                jar = libs_dir / native_art["path"]
                natives.append(jar)
                tasks.append((native_art["url"], jar, native_art.get("sha1"),
                              native_art.get("size")))

    def fetch(task):
        url, path, sha1, size = task
        download(url, path, sha1, progress, size=size)

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(fetch, tasks))

    # extract natives (skip META-INF and manifest)
    for jar in natives:
        try:
            with zipfile.ZipFile(jar) as zf:
                for info in zf.infolist():
                    name = info.filename
                    if name.startswith("META-INF/") or name.endswith("/"):
                        continue
                    target = natives_dir / name
                    if target.exists():
                        continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info) as src, open(target, "wb") as dst:
                        dst.write(src.read())
        except (zipfile.BadZipFile, OSError) as exc:
            log(f"Native extraction warning: {exc}")

    # client jar
    client = data.get("downloads", {}).get("client")
    client_jar = root / "versions" / vid / f"{vid}.jar"
    if client:
        download(client["url"], client_jar, client.get("sha1"), progress,
                 size=client.get("size"))
        classpath.append(client_jar)

    # assets
    assets_root = root / "assets"
    index_info = data.get("assetIndex")
    index_name = data.get("assets", "legacy")
    if index_info:
        index_path = assets_root / "indexes" / f"{index_name}.json"
        download(index_info["url"], index_path, index_info.get("sha1"), progress,
                 size=index_info.get("size"))
        index = json.loads(index_path.read_text(encoding="utf-8"))
        objects = index.get("objects", {})
        total = len(objects)
        log(f"Assets: {total} objects")

        def grab(item):
            name, obj = item
            url = f"{RESOURCES}/{obj['hash'][:2]}/{obj['hash']}"
            dest = assets_root / "objects" / obj["hash"][:2] / obj["hash"]
            download(url, dest, obj["hash"], size=obj.get("size"))

        done = [0]

        def work(item):
            grab(item)
            done[0] += 1
            if progress:
                progress(done[0], total)

        with ThreadPoolExecutor(max_workers=16) as pool:
            list(pool.map(work, objects.items()))

        if index.get("virtual"):
            virtual_dir = assets_root / "virtual" / index_name
            for name, obj in objects.items():
                target = virtual_dir / name
                if target.exists():
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((assets_root / "objects" / obj["hash"][:2] / obj["hash"]).read_bytes())

    # logging config
    logging_cfg = data.get("logging", {}).get("client")
    log_file = None
    if logging_cfg:
        arg = logging_cfg.get("argument", "")
        log_file = root / "assets" / "log_configs" / logging_cfg["file"]["id"]
        download(logging_cfg["file"]["url"], log_file, logging_cfg["file"].get("sha1"),
                 progress, size=logging_cfg["file"].get("size"))

    return {
        "data": data,
        "classpath": classpath,
        "natives_dir": natives_dir,
        "assets_root": assets_root,
        "asset_index": index_name,
        "log_config": (log_file, arg) if log_file else None,
    }


def build_command(ctx, java, ram_mb, player_name, uuid, token, game_dir, root, user_type="msa", server=None):
    data = ctx["data"]
    game_dir = Path(game_dir)
    game_dir.mkdir(parents=True, exist_ok=True)
    sep = ";" if os_name() == "windows" else ":"
    classpath = sep.join(str(p) for p in ctx["classpath"])

    variables = {
        "natives_directory": ctx["natives_dir"],
        "launcher_name": "VoxelSpire",
        "launcher_version": "1.0",
        "classpath": classpath,
        "classpath_separator": sep,
        "library_directory": Path(root) / "libraries",
        "auth_player_name": player_name,
        "version_name": data["id"],
        "game_directory": game_dir,
        "assets_root": ctx["assets_root"],
        "game_assets": ctx["assets_root"] / "virtual" / ctx["asset_index"],
        "assets_index_name": ctx["asset_index"],
        "auth_uuid": uuid,
        "auth_access_token": token,
        "auth_session": token,
        "user_type": user_type,
        "version_type": data.get("type", "release"),
        "user_properties": "{}",
        "clientid": "subcraft",
        "auth_xuid": "0",
        "quickPlayMultiplayer": server or "",
    }
    features = {}
    if server:
        features = {"has_quick_plays_support": True, "is_quick_play_multiplayer": True}

    nd = ctx["natives_dir"]
    ln = variables["launcher_name"]
    lv = variables["launcher_version"]
    jvm_args = [
                "-Xmx%dm" % int(ram_mb),
                "-Xms%dm" % max(512, int(ram_mb // 4)),
                # G1GC tuned for low GC pause (better FPS)
                "-XX:+UseG1GC", "-XX:MaxGCPauseMillis=50",
                "-XX:+ParallelRefProcEnabled",
                "-XX:+UnlockExperimentalVMOptions",
                "-XX:+AlwaysPreTouch",
                "-XX:G1NewSizePercent=30",
                "-XX:G1MaxNewSizePercent=40",
                "-XX:G1HeapRegionSize=8M",
                "-XX:G1ReservePercent=20",
                "-XX:G1HeapWastePercent=5",
                "-XX:G1MixedGCCountTarget=4",
                "-XX:InitiatingHeapOccupancyPercent=15",
                "-XX:G1MixedGCLiveThresholdPercent=90",
                "-XX:SurvivorRatio=32",
                "-XX:+PerfDisableSharedMem",
                "-XX:-UseAdaptiveSizePolicy",
                "-Dfile.encoding=UTF-8",
                f"-Djava.library.path={nd}",
                f"-Djna.tmpdir={nd}",
                f"-Dorg.lwjgl.system.SharedLibraryExtractPath={nd}",
                f"-Dio.netty.native.workdir={nd}",
                f"-Dminecraft.launcher.brand={ln}",
                f"-Dminecraft.launcher.version={lv}"]
    if os_name() == "windows":
        jvm_args.append("-Dos.name=Windows 10")
        jvm_args.append("-Dos.version=10.0")
    if ctx.get("log_config"):
        log_file, log_arg = ctx["log_config"]
        jvm_args.append(substitute(log_arg, {"path": log_file}))

    arguments = data.get("arguments")
    if arguments:
        jvm_args += expand_args(arguments.get("jvm", []), variables, features)
        game_args = expand_args(arguments.get("game", []), variables, features)
    else:
        jvm_args += ["-cp", classpath]
        legacy = data.get("minecraftArguments", "")
        game_args = [substitute(a, variables) for a in legacy.split()]

    cmd = [str(java)] + jvm_args
    if "-cp" not in jvm_args and "-classpath" not in jvm_args:
        cmd += ["-cp", classpath]
    cmd += [data["mainClass"]] + game_args
    return cmd, data


def launch(ctx, java, ram_mb, player_name, uuid, token, game_dir, root, user_type="msa", log=print, server=None):
    cmd, data = build_command(ctx, java, ram_mb, player_name, uuid, token, game_dir, root, user_type, server)
    log(f"Launching {data['id']} with {Path(java).name}")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    return subprocess.Popen(cmd, cwd=str(game_dir), stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace",
                            creationflags=flags)



