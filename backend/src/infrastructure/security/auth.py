"""
Sesiones con dos roles, sin servicios externos:
- admin: usuario por defecto, con la contraseña de MACAMI_ADMIN_PASSWORD.
- viewer: la pareja, que crea su cuenta con una invitación.

El token va firmado (HMAC-SHA256) y caduca. La firma depende de la contraseña
de cada rol, así que cambiarla cierra sus sesiones.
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
    def __init__(self, admin_password: str, secret: str = "", admin_user: str = "admin",
                 clock: Callable[[], float] = time.time):
        self._admin_password = admin_password
        self.admin_user = admin_user
        # Sin secreto configurado, las sesiones se pierden al reiniciar.
        self._secret = (secret or secrets.token_hex(32)).encode()
        self._clock = clock

    @property
    def enabled(self) -> bool:
        return len(self._admin_password) >= MIN_PASSWORD

    def check_admin(self, password: str) -> bool:
        return self.enabled and hmac.compare_digest(
            password.encode(), self._admin_password.encode())

    def issue(self, role: str, key_material: Optional[str] = None) -> str:
        payload = _b64(json.dumps(
            {"role": role, "exp": int(self._clock()) + SESSION_SECONDS}).encode())
        return f"{payload}.{self._sign(payload, self._material(role, key_material))}"

    def role_of(self, token: str,
                viewer_material: Callable[[], Optional[str]] = lambda: None) -> Optional[str]:
        try:
            payload, signature = token.split(".")
            data = json.loads(_unb64(payload))
            role, expires = data["role"], data["exp"]
            if role not in (ADMIN, VIEWER) or self._clock() >= expires:
                return None
            material = self._material(role, viewer_material() if role == VIEWER else None)
            if not material:
                return None
            if not hmac.compare_digest(signature.encode(), self._sign(payload, material).encode()):
                return None
            return role
        except (ValueError, KeyError, TypeError):
            return None

    def _material(self, role: str, viewer: Optional[str]) -> Optional[str]:
        return self._admin_password if role == ADMIN else viewer

    def _sign(self, payload: str, material: str) -> str:
        key = hmac.new(self._secret, material.encode(), hashlib.sha256).digest()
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
