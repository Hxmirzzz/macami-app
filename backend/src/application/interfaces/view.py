"""
Interfaz abstracta para la vista (UI).
Permite cambiar CLI por GUI sin tocar la lógica de aplicación.
Principio OCP: Abierto a extensión, cerrado a modificación.
"""
from abc import ABC, abstractmethod
from typing import Optional


class MainView(ABC):
    """Puerto para la vista principal de la aplicación."""

    @abstractmethod
    def show_welcome(self) -> None:
        pass

    @abstractmethod
    def prompt_search(self) -> str:
        pass

    @abstractmethod
    def prompt_song_selection(self, max_index: int) -> Optional[int]:
        pass

    @abstractmethod
    def show_message(self, message: str, message_type: str = "info") -> None:
        pass

    @abstractmethod
    def confirm_exit(self) -> bool:
        pass

    @abstractmethod
    def clear(self) -> None:
        pass