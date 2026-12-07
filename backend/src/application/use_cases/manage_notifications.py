"""
Caso de uso: avisar a la pareja cuando hay algo nuevo (Web Push).

Los avisos son genéricos a propósito: nunca llevan el texto de la carta, porque
se ven en la pantalla bloqueada.
"""
import threading
from typing import Callable, List, Tuple
from urllib.parse import urlparse

from src.domain.entities.note import NoteKind
from src.domain.repositories.state_repository import StateRepository

MAX_DEVICES = 5

# El servidor hace peticiones a la dirección que envía el navegador: solo se
# aceptan los servicios de avisos conocidos (evita SSRF).
PUSH_HOSTS = (
    "fcm.googleapis.com",                  # Chrome / Android
    "push.apple.com",                      # Safari / iPhone
    "push.services.mozilla.com",           # Firefox
    "notify.windows.com",                  # Edge
)

MESSAGES = {
    NoteKind.DEDICATION: "Te dedicaron una canción 🎵",
    NoteKind.OPEN_WHEN: "Hay una carta nueva guardada para ti 💌",
    NoteKind.MOMENT: "Agregaron un recuerdo a su historia 📸",
}

# send(subscription, payload, private_key) -> False si el dispositivo ya no existe
Sender = Callable[[dict, dict, str], bool]


def is_push_endpoint(url: str) -> bool:
    parsed = urlparse(url)
    host = parsed.hostname or ""
    return parsed.scheme == "https" and any(
        host == known or host.endswith("." + known) for known in PUSH_HOSTS)


class ManageNotificationsUseCase:
    def __init__(self, state: StateRepository, sender: Sender,
                 generate_keys: Callable[[], Tuple[str, str]]):
        self._state = state
        self._send = sender
        self._generate_keys = generate_keys
        self._lock = threading.Lock()

    def _keys(self) -> dict:
        """El par de claves se crea solo la primera vez: no hay que configurarlo."""
        with self._lock:
            keys = self._state.get("push_keys")
            if not keys:
                private, public = self._generate_keys()
                keys = {"private": private, "public": public}
                self._state.put("push_keys", keys)
            return keys

    def public_key(self) -> str:
        return self._keys()["public"]

    def _devices(self) -> List[dict]:
        saved = self._state.get("push_devices")
        return saved["items"] if saved else []

    def count(self) -> int:
        return len(self._devices())

    def subscribe(self, endpoint: str, p256dh: str, auth: str) -> None:
        if not is_push_endpoint(endpoint):
            raise ValueError("Servicio de avisos no reconocido")
        device = {"endpoint": endpoint, "keys": {"p256dh": p256dh, "auth": auth}}
        with self._lock:
            others = [d for d in self._devices() if d["endpoint"] != endpoint]
            self._state.put("push_devices", {"items": (others + [device])[-MAX_DEVICES:]})

    def unsubscribe(self, endpoint: str) -> None:
        with self._lock:
            self._state.put("push_devices", {
                "items": [d for d in self._devices() if d["endpoint"] != endpoint]})

    def forget_all(self) -> None:
        self._state.delete("push_devices")

    def notify(self, body: str) -> int:
        devices = self._devices()
        if not devices:
            return 0
        private = self._keys()["private"]
        payload = {"title": "Macami ♥", "body": body, "url": "/"}
        sent, gone = 0, []
        for device in devices:
            try:
                if self._send(device, payload, private):
                    sent += 1
                else:
                    gone.append(device["endpoint"])
            except Exception:  # un dispositivo con problemas no frena a los demás
                continue
        for endpoint in gone:
            self.unsubscribe(endpoint)
        return sent

    def notify_new_note(self, kind: NoteKind) -> int:
        return self.notify(MESSAGES[kind])
