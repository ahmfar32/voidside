"""Minecraft server list ping (status protocol)."""
import json
import socket
import struct
import time


def _varint(value):
    out = b""
    while True:
        byte = value & 0x7F
        value >>= 7
        out += struct.pack("B", byte | (0x80 if value else 0))
        if not value:
            return out


def _decode_varint(data, index=0):
    value = shift = 0
    while True:
        byte = data[index]
        index += 1
        value |= (byte & 0x7F) << shift
        shift += 7
        if not byte & 0x80:
            return value, index


def _read_varint(sock):
    value = shift = 0
    while True:
        chunk = sock.recv(1)
        if not chunk:
            raise ConnectionError("connection closed")
        byte = chunk[0]
        value |= (byte & 0x7F) << shift
        shift += 7
        if not byte & 0x80:
            return value


def _read_exact(sock, size):
    data = b""
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise ConnectionError("connection closed")
        data += chunk
    return data


_ACTIVE = set()


def close_all():
    """Close sockets of running pings (used when the launcher exits)."""
    for sock in list(_ACTIVE):
        try:
            sock.close()
        except OSError:
            pass


def ping(address, timeout=3.0):
    """Ping a Java server. Returns players/max/latency/version or raises."""
    host, _, port_text = address.partition(":")
    port = int(port_text) if port_text else 25565
    started = time.time()
    sock = socket.create_connection((host, port), timeout=timeout)
    _ACTIVE.add(sock)
    try:
        with sock:
            host_bytes = host.encode("utf-8")
            handshake = (b"\x00" + _varint(767) + _varint(len(host_bytes)) + host_bytes
                         + struct.pack(">H", port) + b"\x01")
            sock.sendall(_varint(len(handshake)) + handshake)
            sock.sendall(b"\x01\x00")  # status request
            length = _read_varint(sock)
            payload = _read_exact(sock, length)
    finally:
        _ACTIVE.discard(sock)

    _, index = _decode_varint(payload)          # packet id
    text_len, index = _decode_varint(payload, index)
    data = json.loads(payload[index:index + text_len].decode("utf-8", "replace"))
    players = data.get("players") or {}
    return {"online": True,
            "latency": int((time.time() - started) * 1000),
            "players": players.get("online", 0),
            "max": players.get("max", 0),
            "version": (data.get("version") or {}).get("name", "?")}
