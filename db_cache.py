"""SQLite-backed metadata cache for fast offline lookups.

Replaces JSON-file-per-version with a single indexed DB:
  - version_meta: id, type, url, json_data, fetched_at
  - asset_index: index_name, json_data, fetched_at

Uses WAL mode and a 60-second busy timeout to survive parallel reads.
"""
import json
import sqlite3
import time
from pathlib import Path

_SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
CREATE TABLE IF NOT EXISTS version_meta (
    id TEXT PRIMARY KEY,
    type TEXT,
    url TEXT,
    json_data TEXT NOT NULL,
    fetched_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS asset_index (
    index_name TEXT PRIMARY KEY,
    json_data TEXT NOT NULL,
    fetched_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_version_meta_type ON version_meta(type);
"""

_MAX_AGE_VERSION = 86400 * 7   # 7 days for version json
_MAX_AGE_ASSET   = 86400 * 14  # 14 days for asset index


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=60, check_same_thread=False)
    conn.executescript(_SCHEMA)
    return conn


class MetaCache:
    """Thread-safe metadata cache backed by SQLite."""

    def __init__(self, root: Path):
        self._path = Path(root) / "meta_cache.db"
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = _connect(self._path)

    # ---------------------------------------------------------------- version
    def get_version(self, vid: str, max_age: float = _MAX_AGE_VERSION):
        row = self._conn.execute(
            "SELECT json_data, fetched_at FROM version_meta WHERE id=?", (vid,)
        ).fetchone()
        if row and time.time() - row[1] < max_age:
            return json.loads(row[0])
        return None

    def put_version(self, vid: str, vtype: str, url: str, data: dict):
        self._conn.execute(
            "INSERT OR REPLACE INTO version_meta(id,type,url,json_data,fetched_at)"
            " VALUES(?,?,?,?,?)",
            (vid, vtype, url, json.dumps(data, separators=(",", ":")), time.time()),
        )
        self._conn.commit()

    # ---------------------------------------------------------------- asset index
    def get_asset_index(self, index_name: str, max_age: float = _MAX_AGE_ASSET):
        row = self._conn.execute(
            "SELECT json_data, fetched_at FROM asset_index WHERE index_name=?",
            (index_name,),
        ).fetchone()
        if row and time.time() - row[1] < max_age:
            return json.loads(row[0])
        return None

    def put_asset_index(self, index_name: str, data: dict):
        self._conn.execute(
            "INSERT OR REPLACE INTO asset_index(index_name,json_data,fetched_at)"
            " VALUES(?,?,?)",
            (index_name, json.dumps(data, separators=(",", ":")), time.time()),
        )
        self._conn.commit()

    # ---------------------------------------------------------------- housekeeping
    def vacuum(self):
        """Remove stale rows and compact the database."""
        cutoff_v = time.time() - _MAX_AGE_VERSION
        cutoff_a = time.time() - _MAX_AGE_ASSET
        self._conn.execute("DELETE FROM version_meta WHERE fetched_at < ?", (cutoff_v,))
        self._conn.execute("DELETE FROM asset_index WHERE fetched_at < ?", (cutoff_a,))
        self._conn.execute("VACUUM")
        self._conn.commit()

    def close(self):
        self._conn.close()
