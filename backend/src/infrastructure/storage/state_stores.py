"""Adaptadores de StateRepository: SQLite local y Supabase."""
import json
import sqlite3
import threading
from pathlib import Path
from typing import Optional

from src.domain.repositories.state_repository import StateRepository
from src.infrastructure.storage.supabase_stores import _TIMEOUT, _SupabaseBase


class SqliteStateRepository(StateRepository):
    def __init__(self, db_path):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock:
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS app_state (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            self._conn.commit()

    def get(self, key: str) -> Optional[dict]:
        with self._lock:
            row = self._conn.execute("SELECT value FROM app_state WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, key: str, value: dict) -> None:
        with self._lock:
            self._conn.execute("INSERT OR REPLACE INTO app_state VALUES (?, ?)",
                               (key, json.dumps(value)))
            self._conn.commit()

    def delete(self, key: str) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM app_state WHERE key = ?", (key,))
            self._conn.commit()


class SupabaseStateRepository(_SupabaseBase, StateRepository):
    def _endpoint(self) -> str:
        return f"{self._url}/rest/v1/app_state"

    def get(self, key: str) -> Optional[dict]:
        r = self._session.get(self._endpoint(), params={"key": f"eq.{key}"}, timeout=_TIMEOUT)
        r.raise_for_status()
        rows = r.json()
        return rows[0]["value"] if rows else None

    def put(self, key: str, value: dict) -> None:
        r = self._session.post(
            self._endpoint(), json={"key": key, "value": value},
            headers={"Prefer": "resolution=merge-duplicates"}, timeout=_TIMEOUT)
        r.raise_for_status()

    def delete(self, key: str) -> None:
        r = self._session.delete(self._endpoint(), params={"key": f"eq.{key}"}, timeout=_TIMEOUT)
        r.raise_for_status()
