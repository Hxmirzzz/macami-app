"""
Entidad de dominio: Nota (dedicatoria, carta "Abrir cuando…" o momento).
El contenido personal NUNCA vive en el código: solo en el almacenamiento
que cada pareja configure (SQLite local, Supabase, etc.).
"""
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum
from typing import Optional, Tuple


class NoteKind(str, Enum):
    DEDICATION = "dedication"   # canción + mensaje
    OPEN_WHEN = "open_when"     # carta que se desbloquea por fecha
    MOMENT = "moment"           # momento de "Nuestra historia"


@dataclass(frozen=True)
class MediaAsset:
    """Metadatos de una imagen adjunta (el binario vive en MediaStorage)."""
    id: str
    content_type: str
    size_bytes: int
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class Note:
    id: str
    kind: NoteKind
    title: str
    body: str
    author: str = ""
    song_id: Optional[str] = None
    song_start_seconds: Optional[int] = None
    highlighted_line: Optional[str] = None
    unlock_at: Optional[datetime] = None
    event_date: Optional[date] = None
    clip_seconds: Optional[int] = None   # 15, 20, 30 o 0 (hasta el final)
    youtube_id: Optional[str] = None     # "" = se quitó el video
    attachment_ids: Tuple[str, ...] = ()
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    MAX_TITLE = 120
    MAX_BODY = 5000

    def __post_init__(self):
        if not self.id:
            raise ValueError("Note requires id")
        if not self.title.strip():
            raise ValueError("Note requires title")
        if len(self.title) > self.MAX_TITLE:
            raise ValueError("Title too long")
        if len(self.body) > self.MAX_BODY:
            raise ValueError("Body too long")
        if self.song_start_seconds is not None and self.song_start_seconds < 0:
            raise ValueError("song_start_seconds cannot be negative")
        if self.clip_seconds is not None and self.clip_seconds not in (0, 15, 20, 30):
            raise ValueError("El fragmento debe durar 15, 20 o 30 segundos")
        if self.youtube_id and not re.fullmatch(r"[A-Za-z0-9_-]{11}", self.youtube_id):
            raise ValueError("Video de YouTube no válido")

    def is_locked(self, now: Optional[datetime] = None) -> bool:
        """Una carta está bloqueada si su fecha de desbloqueo aún no llegó."""
        if self.unlock_at is None:
            return False
        now = now or datetime.now(timezone.utc)
        unlock = self.unlock_at
        if unlock.tzinfo is None:
            unlock = unlock.replace(tzinfo=timezone.utc)
        return now < unlock
