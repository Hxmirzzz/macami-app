"""
Vista CLI
Implementa la interfaz MainView para la terminal.
Principio DIP: Depende de la abstracción MainView.
"""
import os
import sys
from typing import Optional
from src.application.interfaces.view import MainView


class CLIView(MainView):
    """Vista de terminal interactiva."""

    def show_welcome(self) -> None:
        print("\n")
        print("Enhanced Lyrics Player - Arquitectura Hexagonal")
        print("=" * 55)
        print()

    def prompt_search(self) -> str:
        return input("Busca una canción (título o artista): ").strip()

    def prompt_song_selection(self, max_index: int) -> Optional[int]:
        try:
            choice = input(f"\nSelecciona una canción [1-{max_index}] o 0 para volver: ").strip()
            idx = int(choice)
            if idx == 0:
                return None
            if 1 <= idx <= max_index:
                return idx - 1
            print("Opción inválida")
            return self.prompt_song_selection(max_index)
        except ValueError:
            print("Ingresa un número válido")
            return self.prompt_song_selection(max_index)

    def show_message(self, message: str, message_type: str = "info") -> None:
        icons = {
            "info": "ℹ️",
            "success": "✅",
            "error": "❌",
            "warning": "⚠️"
        }
        icon = icons.get(message_type, "ℹ️")
        print(f"{icon} {message}")

    def confirm_exit(self) -> bool:
        choice = input("\n¿Salir? [s/N]: ").strip().lower()
        return choice in ("s", "si", "yes", "y")

    def clear(self) -> None:
        os.system("cls" if os.name == "nt" else "clear")