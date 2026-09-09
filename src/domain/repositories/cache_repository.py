"""
Puerto: Caché
Define el contrato para almacenar datos temporalmente.
Principio ISP: Interfaz mínima para caché.
"""
from abc import ABC, abstractmethod
from typing import Optional, Any


class CacheRepository(ABC):
    """Puerto para almacenamiento en caché."""

    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        pass

    @abstractmethod
    def set(self, key: str, value: Any, ttl_seconds: int = 3600) -> None:
        pass

    @abstractmethod
    def delete(self, key: str) -> None:
        pass

    @abstractmethod
    def clear(self) -> None:
        pass