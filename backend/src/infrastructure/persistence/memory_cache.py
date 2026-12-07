"""
Adaptador: Caché en Memoria
Implementa el puerto CacheRepository.
Principio SRP: Solo almacena y recupera datos en caché.
"""
import time
from typing import Optional, Any, Dict
from src.domain.repositories.cache_repository import CacheRepository


class MemoryCacheRepository(CacheRepository):
    """Implementación en memoria del repositorio de caché."""

    def __init__(self):
        self._cache: Dict[str, dict] = {}

    def get(self, key: str) -> Optional[Any]:
        entry = self._cache.get(key)
        if not entry:
            return None

        if entry["expires_at"] < time.time():
            del self._cache[key]
            return None

        return entry["value"]

    def set(self, key: str, value: Any, ttl_seconds: int = 3600) -> None:
        self._cache[key] = {
            "value": value,
            "expires_at": time.time() + ttl_seconds
        }

    def delete(self, key: str) -> None:
        self._cache.pop(key, None)

    def clear(self) -> None:
        self._cache.clear()