"""
Adaptador: NoteRepository sobre SQLite (stdlib). Opción por defecto:
gratis, sin cuenta y los datos no salen de tu equipo.
Todas las consultas son parametrizadas (sin concatenar SQL).
"""
import json
import sqlite3
import threading
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional

from src.domain.entities.note import Note, NoteKind
from src.domain.repositories.note_repository import NoteRepository

_SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    author TEXT NOT NULL DEFAULT '',
    song_id TEXT,
    song_start_seconds INTEGER,
    highlighted_line TEXT,
    unlock_at TEXT,
    attachment_ids TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    event_date TEXT,
    clip_seconds INTEGER,
    youtube_id TEXT
)
"""


def _dt(value: Optional[str]) -> Optional[datetime]:
    return datetime.fromisoformat(value) if value else None


class SqliteNoteRepository(NoteRepository):
    def __init__(self, db_path):
        db_path = Path(db_path)
        if str(db_path) != ":memory:":
            db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.execute(_SCHEMA)
            # Bases creadas por versiones anteriores: añade las columnas nuevas.
            existing = {r["name"] for r in self._conn.execute("PRAGMA table_info(notes)")}
            for column, kind in (("event_date", "TEXT"), ("clip_seconds", "INTEGER"),
                                 ("youtube_id", "TEXT")):
                if column not in existing:
                    self._conn.execute(f"ALTER TABLE notes ADD COLUMN {column} {kind}")
            self._conn.commit()

    def add(self, note: Note) -> None:
        self._write("INSERT", note)

    def update(self, note: Note) -> None:
        self._write("INSERT OR REPLACE", note)

    def _write(self, verb: str, note: Note) -> None:
        with self._lock:
            self._conn.execute(
                f"{verb} INTO notes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    note.id, note.kind.value, note.title, note.body, note.author,
                    note.song_id, note.song_start_seconds, note.highlighted_line,
                    note.unlock_at.isoformat() if note.unlock_at else None,
                    json.dumps(list(note.attachment_ids)),
                    note.created_at.isoformat(),
                    note.event_date.isoformat() if note.event_date else None,
                    note.clip_seconds,
                    note.youtube_id,
                ),
            )
            self._conn.commit()

    def get(self, note_id: str) -> Optional[Note]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM notes WHERE id = ?", (note_id,)
            ).fetchone()
        return self._to_note(row) if row else None

    def list(self, kind: Optional[NoteKind] = None) -> List[Note]:
        with self._lock:
            if kind:
                rows = self._conn.execute(
                    "SELECT * FROM notes WHERE kind = ? ORDER BY created_at DESC",
                    (kind.value,),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM notes ORDER BY created_at DESC"
                ).fetchall()
        return [self._to_note(r) for r in rows]

    def delete(self, note_id: str) -> bool:
        with self._lock:
            cur = self._conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            self._conn.commit()
            return cur.rowcount > 0

    @staticmethod
    def _to_note(row: sqlite3.Row) -> Note:
        return Note(
            id=row["id"],
            kind=NoteKind(row["kind"]),
            title=row["title"],
            body=row["body"],
            author=row["author"],
            song_id=row["song_id"],
            song_start_seconds=row["song_start_seconds"],
            highlighted_line=row["highlighted_line"],
            unlock_at=_dt(row["unlock_at"]),
            attachment_ids=tuple(json.loads(row["attachment_ids"])),
            created_at=_dt(row["created_at"]),
            event_date=date.fromisoformat(row["event_date"]) if row["event_date"] else None,
            clip_seconds=row["clip_seconds"],
            youtube_id=row["youtube_id"],
        )
