"""
Login con dos roles, sin servicios externos:
- admin: crea, edita y borra.
- viewer: solo ve.

Cada rol tiene su clave (variables de entorno). Al entrar se entrega un token
firmado (HMAC-SHA256) con caducidad. La firma depende de la clave del rol, así
que cambiar una clave cierra las sesiones de ese rol.
"""
import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Callable, Dict, List, Optional

ADMIN = "admin"
VIEWER = "viewer"
MIN_PASSWORD = 8
SESSION_SECONDS = 30 * 24 * 3600


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class AuthService:
    def __init__(self, admin_password: str, viewer_password: str, secret: str = "",
                 clock: Callable[[], float] = time.time):
        self._passwords: Dict[str, str] = {
            role: pwd for role, pwd in ((ADMIN, admin_password), (VIEWER, viewer_password))
            if len(pwd) >= MIN_PASSWORD
        }
        if admin_password and admin_password == viewer_password:
            self._passwords = {}  # claves iguales: ella entraría como admin
        # Sin secreto configurado, las sesiones se pierden al reiniciar.
        self._secret = (secret or secrets.token_hex(32)).encode()
        self._clock = clock

    @property
    def enabled(self) -> bool:
        return ADMIN in self._passwords

    def login(self, password: str) -> Optional[Dict[str, str]]:
        found = None
        for role, expected in self._passwords.items():
            if hmac.compare_digest(password.encode(), expected.encode()):
                found = role
        if not found:
            return None
        payload = _b64(json.dumps(
            {"role": found, "exp": int(self._clock()) + SESSION_SECONDS}).encode())
        return {"token": f"{payload}.{self._sign(payload, found)}", "role": found}

    def role_of(self, token: str) -> Optional[str]:
        try:
            payload, signature = token.split(".")
            data = json.loads(_unb64(payload))
            role, expires = data["role"], data["exp"]
            if role not in self._passwords:
                return None
            if not hmac.compare_digest(signature.encode(), self._sign(payload, role).encode()):
                return None
            return role if self._clock() < expires else None
        except (ValueError, KeyError, TypeError):
            return None

    def _sign(self, payload: str, role: str) -> str:
        key = hmac.new(self._secret, self._passwords[role].encode(), hashlib.sha256).digest()
        return _b64(hmac.new(key, payload.encode(), hashlib.sha256).digest())


class RateLimiter:
    """Cuenta eventos por clave dentro de una ventana de tiempo (en memoria)."""

    def __init__(self, max_events: int, window_seconds: int,
                 clock: Callable[[], float] = time.monotonic):
        self._max = max_events
        self._window = window_seconds
        self._clock = clock
        self._events: Dict[str, List[float]] = {}

    def blocked(self, key: str) -> bool:
        now = self._clock()
        recent = [t for t in self._events.get(key, []) if now - t < self._window]
        if recent:
            self._events[key] = recent
        else:
            self._events.pop(key, None)
        return len(recent) >= self._max

    def record(self, key: str) -> None:
        self._events.setdefault(key, []).append(self._clock())

    def reset(self, key: str) -> None:
        self._events.pop(key, None)
