"""
Caso de uso: la cuenta de la pareja.

Quien administra genera una invitación (de un solo uso, caduca en 7 días) y la
pareja crea con ella su cuenta. La contraseña se guarda solo como hash scrypt.
"""
import hashlib
import hmac
import secrets
import threading
import time
import unicodedata
from datetime import date
from typing import Callable, Optional, Tuple

from src.domain.repositories.state_repository import StateRepository

INVITE_SECONDS = 7 * 24 * 3600
MIN_PASSWORD = 8
PROFILE_FIELDS = ("name", "birthday", "anniversary", "about")


def normalize_name(name: str) -> str:
    """'  Ána  María ' y 'ana maria' son el mismo usuario."""
    text = unicodedata.normalize("NFKD", name)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(text.casefold().split())


def _hash(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class ManageAccountsUseCase:
    def __init__(self, state: StateRepository, reserved_name: str = "admin",
                 clock: Callable[[], float] = time.time):
        self._state = state
        self._reserved = normalize_name(reserved_name)
        self._clock = clock
        self._lock = threading.Lock()
        self._cache: Tuple[bool, Optional[dict]] = (False, None)

    def _partner(self) -> Optional[dict]:
        loaded, value = self._cache
        if not loaded:
            value = self._state.get("partner")
            self._cache = (True, value)
        return value

    def password_fingerprint(self) -> Optional[str]:
        """Material para firmar su sesión: cambia si cambia la contraseña."""
        partner = self._partner()
        return partner["password_hash"] if partner else None

    def profile(self) -> Optional[dict]:
        partner = self._partner()
        return {k: partner.get(k) for k in PROFILE_FIELDS} if partner else None

    def create_invite(self) -> Tuple[str, int]:
        token = secrets.token_urlsafe(24)
        expires = int(self._clock()) + INVITE_SECONDS
        self._state.put("invite", {"digest": _digest(token), "expires": expires})
        return token, expires

    def invite_valid(self, token: str) -> bool:
        invite = self._state.get("invite")
        return bool(
            invite
            and self._clock() < invite["expires"]
            and hmac.compare_digest(invite["digest"], _digest(token))
        )

    def register(self, token: str, name: str, password: str, birthday: Optional[date] = None,
                 anniversary: Optional[date] = None, about: str = "") -> dict:
        name = " ".join(name.split())
        if not name or normalize_name(name) == self._reserved:
            raise ValueError("Elige otro nombre")
        if len(password) < MIN_PASSWORD:
            raise ValueError(f"La contraseña necesita al menos {MIN_PASSWORD} caracteres")
        with self._lock:
            if not self.invite_valid(token):
                raise PermissionError("Esta invitación ya no es válida. Pide una nueva.")
            salt = secrets.token_bytes(16)
            partner = {
                "name": name,
                "birthday": birthday.isoformat() if birthday else None,
                "anniversary": anniversary.isoformat() if anniversary else None,
                "about": about.strip(),
                "salt": salt.hex(),
                "password_hash": _hash(password, salt),
            }
            self._state.put("partner", partner)
            self._state.delete("invite")
            self._cache = (True, partner)
        return {k: partner[k] for k in PROFILE_FIELDS}

    def check_login(self, username: str, password: str) -> bool:
        partner = self._partner()
        if not partner or normalize_name(username) != normalize_name(partner["name"]):
            return False
        return hmac.compare_digest(
            partner["password_hash"], _hash(password, bytes.fromhex(partner["salt"])))

    def remove_partner(self) -> None:
        with self._lock:
            self._state.delete("partner")
            self._state.delete("invite")
            self._cache = (True, None)
