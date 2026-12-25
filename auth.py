"""Microsoft / offline accounts for Minecraft."""
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid as uuidlib
from pathlib import Path

CLIENT_ID = "00000000402b5328"  # public Minecraft-launcher client id
SCOPE = "service::user.auth.xboxlive.com::MBI_SSL"
DEVICE_CODE_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode"
TOKEN_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/token"
XBL_URL = "https://user.auth.xboxlive.com/user/authenticate"
XSTS_URL = "https://xsts.auth.xboxlive.com/xsts/authorize"
MC_LOGIN_URL = "https://api.minecraftservices.com/authentication/login_with_xbox"
MC_PROFILE_URL = "https://api.minecraftservices.com/minecraft/profile"


class AuthError(Exception):
    pass


def _post(url, data=None, payload=None, token=None):
    headers = {"Accept": "application/json", "User-Agent": "VoxelSpire/1.0"}
    body = None
    if payload is not None:
        body = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    elif data is not None:
        body = urllib.parse.urlencode(data).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        try:
            return json.loads(detail)
        except ValueError:
            raise AuthError(f"HTTP {exc.code}: {detail[:300]}") from exc


class DeviceCode:
    def __init__(self, data):
        self.user_code = data["user_code"]
        self.device_code = data["device_code"]
        self.verification_uri = data.get("verification_uri", "https://microsoft.com/link")
        self.interval = int(data.get("interval", 5))
        self.expires_in = int(data.get("expires_in", 900))


def start_device_login():
    data = _post(DEVICE_CODE_URL, data={"client_id": CLIENT_ID, "scope": SCOPE})
    if "device_code" not in data:
        raise AuthError(data.get("error_description", "Device code request failed"))
    return DeviceCode(data)


def wait_for_token(device: DeviceCode, on_wait=None, cancelled=lambda: False):
    deadline = time.time() + device.expires_in
    while time.time() < deadline:
        if cancelled():
            raise AuthError("Login cancelled")
        time.sleep(device.interval)
        data = _post(TOKEN_URL, data={
            "client_id": CLIENT_ID,
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            "device_code": device.device_code,
        })
        if "access_token" in data:
            return data["access_token"]
        err = data.get("error")
        if err == "authorization_pending":
            if on_wait:
                on_wait()
            continue
        if err == "slow_down":
            device.interval += 5
            continue
        raise AuthError(data.get("error_description") or err or "Login failed")
    raise AuthError("The code expired, try again")


def login_microsoft(device: DeviceCode, on_wait=None, cancelled=lambda: False):
    """Full chain: Microsoft token -> Xbox Live -> XSTS -> Minecraft profile."""
    ms_token = wait_for_token(device, on_wait, cancelled)

    xbl = _post(XBL_URL, payload={
        "Properties": {"AuthMethod": "RPS", "SiteName": "user.auth.xboxlive.com",
                       "RpsTicket": f"d={ms_token}"},
        "RelyingParty": "http://auth.xboxlive.com",
        "TokenType": "JWT",
    })
    if "Token" not in xbl:
        raise AuthError("Xbox Live authentication failed")

    xsts = _post(XSTS_URL, payload={
        "Properties": {"SandboxId": "RETAIL", "UserTokens": [xbl["Token"]]},
        "RelyingParty": "rp://api.minecraftservices.com/",
        "TokenType": "JWT",
    })
    if "Token" not in xsts:
        xerr = xsts.get("XErr")
        if xerr == 2148916233:
            raise AuthError("This Microsoft account has no Xbox profile. Create one at xbox.com.")
        if xerr == 2148916238:
            raise AuthError("This is a child account and needs a parent's approval.")
        raise AuthError(f"XSTS failed (XErr {xerr})")

    uhs = xsts["DisplayClaims"]["xui"][0]["uhs"]
    mc = _post(MC_LOGIN_URL, payload={"identityToken": f"XBL3.0 x={uhs};{xsts['Token']}"})
    if "access_token" not in mc:
        raise AuthError(
            "Minecraft login failed.\n"
            "Make sure you own Minecraft Java Edition on this Microsoft account.\n"
            f"Server said: {mc.get('error', 'unknown error')}")

    profile = _post(MC_PROFILE_URL, token=mc["access_token"])
    if "id" not in profile:
        raise AuthError("No Minecraft profile found - the account may not own the game.")
    return {
        "name": profile["name"],
        "uuid": profile["id"],
        "token": mc["access_token"],
        "user_type": "msa",
    }


def offline_account(name):
    digest = hashlib.md5(f"OfflinePlayer:{name}".encode("utf-8")).digest()
    player_uuid = str(uuidlib.UUID(bytes=digest, version=3))
    return {"name": name, "uuid": player_uuid, "token": "0", "user_type": "legacy"}


def load_account(path):
    try:
        return json.loads(open(path, encoding="utf-8").read())
    except (OSError, ValueError):
        return None


def save_account(path, account):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(account, f)


def upload_skin(token, image_path, variant="classic"):
    """Upload a 64x64 PNG skin to the signed-in Microsoft account."""
    boundary = uuidlib.uuid4().hex
    data = Path(image_path).read_bytes()
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="variant"\r\n\r\n'
            f'{variant}\r\n--{boundary}\r\nContent-Disposition: form-data; '
            f'name="file"; filename="skin.png"\r\nContent-Type: image/png\r\n\r\n').encode()
    body = head + data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        "https://api.minecraftservices.com/minecraft/profile/skins", data=body,
        method="PUT", headers={"Authorization": f"Bearer {token}",
                               "Content-Type": f"multipart/form-data; boundary={boundary}",
                               "User-Agent": "VoxelSpire/1.0"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def is_token_valid(account):
    """Return True when the stored token is likely still valid (not expired)."""
    if not account or account.get("user_type") != "msa":
        return True  # offline never expires
    acquired = account.get("token_acquired", 0)
    expires_in = account.get("token_expires_in", 86400)
    # treat as expired 5 minutes early for safety
    return time.time() < acquired + expires_in - 300
