"""
Puerto: Repositorio de Notas.
Cada backend de almacenamiento (SQLite, Supabase...) implementa este contrato.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from src.domain.entities.note import Note, NoteKind


class NoteRepository(ABC):
    @abstractmethod
    def add(self, note: Note) -> None: ...

    @abstractmethod
    def get(self, note_id: str) -> Optional[Note]: ...

    @abstractmethod
    def list(self, kind: Optional[NoteKind] = None) -> List[Note]: ...

    @abstractmethod
    def update(self, note: Note) -> None: ...

    @abstractmethod
    def delete(self, note_id: str) -> bool: ...
