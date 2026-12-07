"""Puerto: pequeños documentos por clave (cuenta de la pareja, invitación)."""
from abc import ABC, abstractmethod
from typing import Optional


class StateRepository(ABC):
    @abstractmethod
    def get(self, key: str) -> Optional[dict]: ...

    @abstractmethod
    def put(self, key: str, value: dict) -> None: ...

    @abstractmethod
    def delete(self, key: str) -> None: ...
