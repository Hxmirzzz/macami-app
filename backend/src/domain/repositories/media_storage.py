"""
Puerto: Almacenamiento de imágenes adjuntas.
"""
from abc import ABC, abstractmethod
from typing import Optional, Tuple
from src.domain.entities.note import MediaAsset


class MediaStorage(ABC):
    @abstractmethod
    def save(self, data: bytes, content_type: str) -> MediaAsset:
        """Guarda un binario ya validado/sanitizado y devuelve sus metadatos."""

    @abstractmethod
    def read(self, asset_id: str) -> Optional[Tuple[bytes, str]]:
        """Devuelve (bytes, content_type) o None si no existe."""

    @abstractmethod
    def delete(self, asset_id: str) -> bool: ...

    def signed_url(self, asset_id: str, expires_seconds: int = 300) -> Optional[str]:
        """URL temporal directa al proveedor. None => servir vía la API."""
        return None
