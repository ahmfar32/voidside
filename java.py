"""Locate, verify or download a Java runtime."""
import os
import platform
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path

def _adoptium_url(major):
    """Build Adoptium download URL for the current architecture."""
    import platform
    machine = platform.machine().lower()
    arch = "aarch64" if machine in ("arm64", "aarch64") else "x64"
    return (f"https://api.adoptium.net/v3/binary/latest/{major}/ga/windows/{arch}/jre/"
            "hotspot/normal/eclipse?project=jdk")

# kept for back-compat
ADOPTIUM = ("https://api.adoptium.net/v3/binary/latest/{major}/ga/windows/x64/jre/"
            "hotspot/normal/eclipse?project=jdk")


def _candidates(base):
    base = Path(base)
    if base.name.lower() in ("bin", "java.exe"):
        return [base / "java.exe"] if base.name.lower() == "bin" else [base]
    return [base / "bin" / "java.exe"]


_VERSION_CACHE = {}


def java_major(java):
    java = Path(java)
    try:
        key = (str(java), java.stat().st_mtime)
    except OSError:
        key = (str(java), 0)
    if key not in _VERSION_CACHE:
        _VERSION_CACHE[key] = _probe_major(java)
    return _VERSION_CACHE[key]


def _probe_major(java):
    try:
        out = subprocess.run([str(java), "-version"], capture_output=True, text=True,
                             timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        text = (out.stderr or "") + (out.stdout or "")
        for line in text.splitlines():
            if "version" in line:
                token = line.split("version")[1].strip().strip('"')
                major = token.split(".")[0] if not token.startswith("1.") else token.split(".")[1]
                return int(major.split("-")[0])
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return None


def find_java(launcher_dir=None, extra=None):
    """Return (path, major) of the best Java found, or (None, None)."""
    if extra:
        chosen = Path(extra)
        if chosen.exists():
            major = java_major(chosen)
            if major:
                return chosen, major
    candidates = []
    if launcher_dir:
        candidates += [Path(launcher_dir) / "jre" / "bin" / "java.exe"]
        candidates += sorted((Path(launcher_dir) / "jre").glob("*/bin/java.exe"))
    home = os.environ.get("JAVA_HOME")
    if home:
        candidates.append(Path(home) / "bin" / "java.exe")
    found = shutil.which("java")
    if found:
        candidates.append(Path(found))
    roots = [
        os.environ.get("APPDATA", "") + r"\.minecraft\runtime",
        r"C:\Program Files\Java",
        r"C:\Program Files\Eclipse Adoptium",
        r"C:\Program Files\Microsoft",
        r"C:\Program Files\Zulu",
        os.environ.get("LOCALAPPDATA", "") + r"\Programs",
    ]
    for root in roots:
        base = Path(root)
        if base.is_dir():
            candidates += sorted(base.glob("**/bin/java.exe"))[:10]
    best = (None, 0)
    seen = set()
    for cand in candidates:
        try:
            key = cand.resolve()
        except OSError:
            continue
        if key in seen or not cand.exists():
            continue
        seen.add(key)
        major = java_major(cand)
        if major and major > best[1]:
            best = (cand, major)
    return best


def download_java(dest_dir, progress=None, major=21):
    """Download Temurin JRE and extract it under dest_dir/jre. Returns java path."""
    dest_dir = Path(dest_dir)
    jre = dest_dir / "jre"
    jre.mkdir(parents=True, exist_ok=True)
    archive = dest_dir / f"jre{major}.zip"
    url = _adoptium_url(major)
    req = urllib.request.Request(url, headers={"User-Agent": "VoxelSpire/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(archive, "wb") as f:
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
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(jre)
    archive.unlink(missing_ok=True)
    candidates = sorted(jre.glob("*/bin/java.exe"))
    if not candidates:
        raise RuntimeError("Java was not found after extraction")
    for candidate in candidates:
        if _probe_major(candidate) == major:
            return candidate
    return max(candidates, key=lambda path: _probe_major(path) or 0)
