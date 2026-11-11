"""
Adaptador: MediaStorage en carpeta local. Los archivos se nombran con UUID
(nunca con el nombre que envía el usuario), lo que evita path traversal.
"""
import re
import uuid
from pathlib import Path
from typing import Optional, Tuple

from src.domain.entities.note import MediaAsset
from src.domain.repositories.media_storage import MediaStorage

_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
_MIME = {v: k for k, v in _EXT.items()}


class LocalMediaStorage(MediaStorage):
    def __init__(self, directory):
        self._dir = Path(directory)
        self._dir.mkdir(parents=True, exist_ok=True)

    def save(self, data: bytes, content_type: str) -> MediaAsset:
        if content_type not in _EXT:
            raise ValueError("Tipo de contenido no permitido")
        asset_id = uuid.uuid4().hex
        (self._dir / f"{asset_id}{_EXT[content_type]}").write_bytes(data)
        return MediaAsset(id=asset_id, content_type=content_type, size_bytes=len(data))

    def _find(self, asset_id: str) -> Optional[Path]:
        if not _ID_RE.match(asset_id):
            return None
        for ext in _MIME:
            path = self._dir / f"{asset_id}{ext}"
            if path.is_file():
                return path
        return None

    def read(self, asset_id: str) -> Optional[Tuple[bytes, str]]:
        path = self._find(asset_id)
        if not path:
            return None
        return path.read_bytes(), _MIME[path.suffix]

    def delete(self, asset_id: str) -> bool:
        path = self._find(asset_id)
        if not path:
            return False
        path.unlink()
        return True
