"""
Gestor de Temas Visuales
Principio OCP: Nuevos temas se añaden sin modificar código existente.
Principio SRP: Solo gestiona colores y estilos visuales.
"""
from dataclasses import dataclass
from typing import Dict


@dataclass
class Theme:
    """Definición de un tema visual."""
    name: str
    primary: str
    secondary: str
    accent: str
    muted: str
    bg: str
    success: str
    error: str
    warning: str
    border_char: str = "█"
    progress_filled: str = "█"
    progress_empty: str = "░"
    progress_pulse: str = "▓"


class ThemeManager:
    """Gestiona los temas disponibles y el tema activo."""

    THEMES: Dict[str, Theme] = {
        "spotify": Theme(
            name="spotify",
            primary="\033[32m",
            secondary="\033[37m",
            accent="\033[92m",
            muted="\033[90m",
            bg="\033[40m",
            success="\033[32m",
            error="\033[31m",
            warning="\033[33m",
        ),
        "dark": Theme(
            name="dark",
            primary="\033[36m",
            secondary="\033[37m",
            accent="\033[96m",
            muted="\033[90m",
            bg="\033[40m",
            success="\033[36m",
            error="\033[31m",
            warning="\033[33m",
        ),
        "neon": Theme(
            name="neon",
            primary="\033[35m",
            secondary="\033[36m",
            accent="\033[33m",
            muted="\033[34m",
            bg="\033[40m",
            success="\033[92m",
            error="\033[91m",
            warning="\033[93m",
        ),
    }

    def __init__(self, initial_theme: str = "spotify"):
        self._current = self.THEMES.get(initial_theme, self.THEMES["spotify"])

    @property
    def current(self) -> Theme:
        return self._current

    def next_theme(self) -> Theme:
        """Rota al siguiente tema disponible."""
        names = list(self.THEMES.keys())
        idx = names.index(self._current.name)
        next_name = names[(idx + 1) % len(names)]
        self._current = self.THEMES[next_name]
        return self._current

    def set_theme(self, name: str) -> bool:
        if name in self.THEMES:
            self._current = self.THEMES[name]
            return True
        return False

    def reset(self) -> str:
        return "\033[0m"

    def hide_cursor(self) -> str:
        return "\033[?25l"

    def show_cursor(self) -> str:
        return "\033[?25h"

    def move_cursor_home(self) -> str:
        return "\033[H"