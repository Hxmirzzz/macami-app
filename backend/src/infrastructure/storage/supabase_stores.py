"""
Adaptadores Supabase (PostgREST + Storage) usando solo `requests`.
La clave service_role vive únicamente en variables de entorno del backend:
jamás debe llegar al navegador ni al repositorio.
El esquema SQL está en docs/supabase/schema.sql (RLS activado).
"""
import uuid
from datetime import date, datetime
from typing import List, Optional, Tuple
from urllib.parse import urlparse

import requests

from src.domain.entities.note import MediaAsset, Note, NoteKind
from src.domain.repositories.media_storage import MediaStorage
from src.domain.repositories.note_repository import NoteRepository

_EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
_MIME = {v: k for k, v in _EXT.items()}
_TIMEOUT = 15


def project_url(url: str) -> str:
    """Se queda solo con https://xxxx.supabase.co aunque se pegue con /rest/v1/."""
    text = url.strip().strip("\"'")
    parsed = urlparse(text if "://" in text else f"https://{text}")
    return f"{parsed.scheme}://{parsed.netloc}"


def explain_error(exc: requests.RequestException) -> str:
    """Mensaje accionable, sin claves ni datos personales."""
    response = exc.response
    if response is None:
        return ("No se pudo conectar con Supabase. Revisa SUPABASE_URL: "
                "debe ser como https://xxxx.supabase.co")
    try:
        code = response.json().get("code") or ""
    except (ValueError, AttributeError):
        code = ""
    status = response.status_code
    if status == 401:
        return "Supabase rechazó la clave. Revisa SUPABASE_SERVICE_KEY (la secret key)."
    if code == "42501" or status == 403:
        return ("Supabase negó el permiso. Usa la secret key (no la publishable) "
                "y ejecuta schema.sql completo.")
    if code in ("PGRST204", "42703"):
        return "Falta actualizar la base de datos: ejecuta schema.sql en Supabase."
    if code in ("PGRST205", "42P01") or status == 404:
        return ("Supabase no encuentra la tabla. Ejecuta schema.sql en este mismo "
                "proyecto y revisa SUPABASE_URL.")
    return f"Supabase respondió con un error {status} {code}".strip() + "."


class _SupabaseBase:
    def __init__(self, url: str, service_key: str):
        self._url = project_url(url)
        service_key = service_key.strip().strip("\"'")
        self._session = requests.Session()
        self._session.headers.update({
            "apikey": service_key,
            "Authorization": f"Bearer {service_key}",
        })


class SupabaseNoteRepository(_SupabaseBase, NoteRepository):
    def _endpoint(self) -> str:
        return f"{self._url}/rest/v1/notes"

    def add(self, note: Note) -> None:
        r = self._session.post(
            self._endpoint(), json=self._to_row(note), timeout=_TIMEOUT
        )
        r.raise_for_status()

    def update(self, note: Note) -> None:
        r = self._session.patch(
            self._endpoint(), params={"id": f"eq.{note.id}"},
            json=self._to_row(note), timeout=_TIMEOUT,
        )
        r.raise_for_status()

    def get(self, note_id: str) -> Optional[Note]:
        r = self._session.get(
            self._endpoint(), params={"id": f"eq.{note_id}"}, timeout=_TIMEOUT
        )
        r.raise_for_status()
        rows = r.json()
        return self._to_note(rows[0]) if rows else None

    def list(self, kind: Optional[NoteKind] = None) -> List[Note]:
        params = {"order": "created_at.desc"}
        if kind:
            params["kind"] = f"eq.{kind.value}"
        r = self._session.get(self._endpoint(), params=params, timeout=_TIMEOUT)
        r.raise_for_status()
        return [self._to_note(row) for row in r.json()]

    def delete(self, note_id: str) -> bool:
        r = self._session.delete(
            self._endpoint(),
            params={"id": f"eq.{note_id}"},
            headers={"Prefer": "return=representation"},
            timeout=_TIMEOUT,
        )
        r.raise_for_status()
        return bool(r.json())

    @staticmethod
    def _to_row(n: Note) -> dict:
        # Columnas nuevas: solo se envían si tienen valor (0 y "" cuentan).
        extra = {k: v for k, v in (("clip_seconds", n.clip_seconds),
                                   ("youtube_id", n.youtube_id)) if v is not None}
        return {
            **extra,
            "id": n.id, "kind": n.kind.value, "title": n.title, "body": n.body,
            "author": n.author, "song_id": n.song_id,
            "song_start_seconds": n.song_start_seconds,
            "highlighted_line": n.highlighted_line,
            "unlock_at": n.unlock_at.isoformat() if n.unlock_at else None,
            "attachment_ids": list(n.attachment_ids),
            "created_at": n.created_at.isoformat(),
            "event_date": n.event_date.isoformat() if n.event_date else None,
        }

    @staticmethod
    def _to_note(row: dict) -> Note:
        def dt(v):
            return datetime.fromisoformat(v.replace("Z", "+00:00")) if v else None
        return Note(
            id=row["id"], kind=NoteKind(row["kind"]), title=row["title"],
            body=row["body"], author=row.get("author") or "",
            song_id=row.get("song_id"),
            song_start_seconds=row.get("song_start_seconds"),
            highlighted_line=row.get("highlighted_line"),
            unlock_at=dt(row.get("unlock_at")),
            attachment_ids=tuple(row.get("attachment_ids") or ()),
            created_at=dt(row["created_at"]),
            event_date=date.fromisoformat(row["event_date"]) if row.get("event_date") else None,
            clip_seconds=row.get("clip_seconds"),
            youtube_id=row.get("youtube_id"),
        )


class SupabaseMediaStorage(_SupabaseBase, MediaStorage):
    """Bucket PRIVADO: las imágenes solo se ven con URL firmada temporal."""

    def __init__(self, url: str, service_key: str, bucket: str = "macami-media"):
        super().__init__(url, service_key)
        self._bucket = bucket

    def _object(self, path: str) -> str:
        return f"{self._url}/storage/v1/object/{self._bucket}/{path}"

    def save(self, data: bytes, content_type: str) -> MediaAsset:
        if content_type not in _EXT:
            raise ValueError("Tipo de contenido no permitido")
        asset_id = uuid.uuid4().hex
        r = self._session.post(
            self._object(f"{asset_id}{_EXT[content_type]}"),
            data=data, headers={"Content-Type": content_type}, timeout=_TIMEOUT,
        )
        r.raise_for_status()
        return MediaAsset(id=asset_id, content_type=content_type, size_bytes=len(data))

    def _path_for(self, asset_id: str) -> Optional[Tuple[str, str]]:
        # Resolvemos la extensión listando por prefijo del UUID.
        r = self._session.post(
            f"{self._url}/storage/v1/object/list/{self._bucket}",
            json={"prefix": "", "search": asset_id, "limit": 1},
            timeout=_TIMEOUT,
        )
        r.raise_for_status()
        for item in r.json():
            name = item.get("name", "")
            if name.startswith(asset_id):
                mime = _MIME.get(name[len(asset_id):])
                if mime:
                    return name, mime
        return None

    def read(self, asset_id: str) -> Optional[Tuple[bytes, str]]:
        found = self._path_for(asset_id)
        if not found:
            return None
        name, mime = found
        r = self._session.get(self._object(name), timeout=_TIMEOUT)
        if r.status_code in (400, 404):
            return None
        r.raise_for_status()
        return r.content, mime

    def delete(self, asset_id: str) -> bool:
        found = self._path_for(asset_id)
        if not found:
            return False
        r = self._session.delete(self._object(found[0]), timeout=_TIMEOUT)
        r.raise_for_status()
        return True

    def signed_url(self, asset_id: str, expires_seconds: int = 300) -> Optional[str]:
        found = self._path_for(asset_id)
        if not found:
            return None
        r = self._session.post(
            f"{self._url}/storage/v1/object/sign/{self._bucket}/{found[0]}",
            json={"expiresIn": expires_seconds}, timeout=_TIMEOUT,
        )
        r.raise_for_status()
        signed = r.json().get("signedURL", "")
        return f"{self._url}/storage/v1{signed}" if signed else None
