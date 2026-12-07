"""
Caso de uso: gestionar notas (dedicatorias, cartas "Abrir cuando…", momentos).
Aplica las reglas de negocio: cartas bloqueadas no revelan su contenido,
las imágenes se validan por contenido real y se limpian de metadatos.
"""
import re
import uuid
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
from typing import Callable, List, Optional, Tuple

from src.domain.entities.note import MediaAsset, Note, NoteKind
from src.domain.repositories.media_storage import MediaStorage
from src.domain.repositories.note_repository import NoteRepository
from src.domain.services.media_policy import validate_image

_ASSET_ID_RE = re.compile(r"^[0-9a-f]{32}$")

Sanitizer = Callable[[bytes, str], Tuple[bytes, str]]


@dataclass(frozen=True)
class NoteView:
    note: Note
    locked: bool


class ManageNotesUseCase:
    def __init__(
        self,
        notes: NoteRepository,
        media: MediaStorage,
        sanitizer: Optional[Sanitizer] = None,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ):
        self._notes = notes
        self._media = media
        self._sanitizer = sanitizer
        self._clock = clock

    @property
    def media(self) -> MediaStorage:
        return self._media

    def create_note(
        self,
        kind: NoteKind,
        title: str,
        body: str,
        author: str = "",
        song_id: Optional[str] = None,
        song_start_seconds: Optional[int] = None,
        highlighted_line: Optional[str] = None,
        unlock_at: Optional[datetime] = None,
        attachment_ids: Tuple[str, ...] = (),
        event_date: Optional[date] = None,
        clip_seconds: Optional[int] = None,
        youtube_id: Optional[str] = None,
    ) -> Note:
        for asset_id in attachment_ids:
            if not _ASSET_ID_RE.match(asset_id):
                raise ValueError("Identificador de adjunto inválido")
        note = Note(
            id=uuid.uuid4().hex, kind=kind, title=title.strip(), body=body,
            author=author, song_id=song_id, song_start_seconds=song_start_seconds,
            highlighted_line=highlighted_line, unlock_at=unlock_at,
            event_date=event_date, clip_seconds=clip_seconds, youtube_id=youtube_id,
            attachment_ids=tuple(attachment_ids), created_at=self._clock(),
        )
        self._notes.add(note)
        return note

    def update_note(self, note_id: str, **changes) -> Optional[Note]:
        """Reemplaza el contenido; conserva id y fecha de creación."""
        current = self._notes.get(note_id)
        if not current:
            return None
        changes["attachment_ids"] = tuple(changes.get("attachment_ids", current.attachment_ids))
        for asset_id in changes["attachment_ids"]:
            if not _ASSET_ID_RE.match(asset_id):
                raise ValueError("Identificador de adjunto inválido")
        if "title" in changes:
            changes["title"] = changes["title"].strip()
        updated = replace(current, **changes)
        self._notes.update(updated)
        for asset_id in set(current.attachment_ids) - set(updated.attachment_ids):
            self._media.delete(asset_id)
        return updated

    def list_notes(self, kind: Optional[NoteKind] = None, reveal: bool = False) -> List[NoteView]:
        return [self._view(n, reveal) for n in self._notes.list(kind)]

    def get_note(self, note_id: str, reveal: bool = False) -> Optional[NoteView]:
        note = self._notes.get(note_id)
        return self._view(note, reveal) if note else None

    def delete_note(self, note_id: str) -> bool:
        """Borrado real: elimina también las imágenes adjuntas (ISO A.8.10)."""
        note = self._notes.get(note_id)
        if not note:
            return False
        for asset_id in note.attachment_ids:
            self._media.delete(asset_id)
        return self._notes.delete(note_id)

    def upload_image(self, data: bytes) -> MediaAsset:
        mime = validate_image(data)
        if self._sanitizer:
            data, mime = self._sanitizer(data, mime)
            validate_image(data)  # revalida el resultado re-codificado
        return self._media.save(data, mime)

    def _view(self, note: Note, reveal: bool = False) -> NoteView:
        """`reveal`: quien administra ve las cartas bloqueadas que escribió."""
        if note.is_locked(self._clock()):
            if reveal:
                return NoteView(note=note, locked=True)
            hidden = replace(
                note, body="", attachment_ids=(), song_id=None,
                song_start_seconds=None, highlighted_line=None, youtube_id=None,
            )
            return NoteView(note=hidden, locked=True)
        return NoteView(note=note, locked=False)
