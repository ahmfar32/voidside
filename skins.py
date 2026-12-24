"""Fetch Minecraft skins by player name and manage the local skin library."""
import base64
import json
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = "VoxelSpire/1.0"


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read()


def fetch_player_skin(name, dest_dir):
    """Download the current skin of a Minecraft player. Returns the saved path."""
    data = json.loads(_get(f"https://api.mojang.com/users/profiles/minecraft/{name}"))
    player_uuid = data["id"]
    profile = json.loads(_get(
        f"https://sessionserver.mojang.com/session/minecraft/profile/{player_uuid}"))
    textures = None
    for prop in profile.get("properties", []):
        if prop.get("name") == "textures":
            textures = json.loads(base64.b64decode(prop["value"]))
            break
    url = (textures or {}).get("textures", {}).get("SKIN", {}).get("url")
    if not url:
        raise ValueError("This player has no custom skin")
    dest = Path(dest_dir) / f"{data['name']}.png"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(_get(url))
    return dest


def list_local_skins(dest_dir):
    folder = Path(dest_dir)
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*.png"), key=lambda p: p.stem.lower())


def list_capes(dest_dir):
    folder = Path(dest_dir) / "capes"
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*.png"), key=lambda p: p.stem.lower())


def sync_cape_to_mod(game_dir, name, cape_path):
    """Copy the player's cape into CustomSkinLoader's LocalSkin/capes folder."""
    dest = (Path(game_dir) / "CustomSkinLoader" / "LocalSkin" / "capes"
            / f"{name}.png")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(Path(cape_path).read_bytes())
    return dest


def prioritize_local_skin(game_dir):
    """Make CustomSkinLoader try local skin files before online APIs."""
    config_file = Path(game_dir) / "CustomSkinLoader" / "CustomSkinLoader.json"
    try:
        data = json.loads(config_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    loadlist = data.get("loadlist") or []
    local = next((item for item in loadlist if item.get("name") == "LocalSkin"), None)
    if local is None:
        return False
    others = [item for item in loadlist if item is not local]
    head = [item for item in others if item.get("type") == "GameProfile"]
    rest = [item for item in others if item.get("type") != "GameProfile"]
    data["loadlist"] = head + [local] + rest
    try:
        config_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError:
        return False
    return True


def publish_skin(server, username, png_path, upload_key=""):
    """Upload a skin PNG to our skin server."""
    data = Path(png_path).read_bytes()
    url = f"{server.rstrip('/')}/skin/{urllib.parse.quote(username)}"
    request = urllib.request.Request(url, data=data, method="PUT", headers={
        "Content-Type": "image/png", "User-Agent": USER_AGENT,
        "X-Upload-Key": upload_key})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def configure_provider(game_dir, server):
    """Add (or move) our skin server in CustomSkinLoader's loadlist."""
    config_file = Path(game_dir) / "CustomSkinLoader" / "CustomSkinLoader.json"
    try:
        data = json.loads(config_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    loadlist = [item for item in data.get("loadlist", [])
                if item.get("name") not in ("VoxelSpire", "VoidSide")]
    provider = {"name": "VoxelSpire", "type": "CustomSkinAPI",
                "root": server.rstrip("/") + "/"}
    index = next((i for i, item in enumerate(loadlist)
                  if item.get("name") == "LocalSkin"), -1)
    loadlist.insert(index + 1 if index >= 0 else 0, provider)
    data["loadlist"] = loadlist
    try:
        config_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError:
        return False
    return True
