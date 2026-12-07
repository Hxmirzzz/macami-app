"""
Búsqueda de canciones con la API oficial de YouTube (YouTube Data API v3).
La clave vive solo en el servidor y se envía por cabecera, nunca en la URL.
Solo devuelve videos que se pueden reproducir fuera de YouTube.
"""
import html
import time
from typing import List

import requests

SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
CACHE_SECONDS = 24 * 3600
CACHE_ITEMS = 200


class YouTubeUnavailable(Exception):
    """Mensaje apto para mostrar a la persona."""


class YouTubeClient:
    def __init__(self, api_key: str):
        self._key = api_key.strip()
        self._session = requests.Session()
        self._cache: dict = {}

    def search(self, query: str) -> List[dict]:
        key = " ".join(query.casefold().split())
        cached = self._cache.get(key)
        # La cuota gratuita es limitada: repetir una búsqueda no la gasta.
        if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
            return cached[1]
        try:
            response = self._session.get(
                SEARCH_URL,
                params={
                    "part": "snippet", "type": "video", "q": query, "maxResults": 15,
                    "videoCategoryId": "10",       # Música
                    "videoEmbeddable": "true", "videoSyndicated": "true",
                },
                headers={"X-goog-api-key": self._key},
                timeout=10,
            )
        except requests.RequestException:
            raise YouTubeUnavailable("YouTube no respondió. Inténtalo de nuevo.")
        if response.status_code != 200:
            raise YouTubeUnavailable(self._explain(response))
        results = [
            {
                "id": item["id"]["videoId"],
                "title": html.unescape(item["snippet"]["title"]),
                "channel": html.unescape(item["snippet"]["channelTitle"]).removesuffix(" - Topic"),
                "thumbnail": item["snippet"]["thumbnails"]["default"]["url"],
            }
            for item in response.json().get("items", [])
            if item.get("id", {}).get("videoId")
        ]
        while len(self._cache) >= CACHE_ITEMS:
            self._cache.pop(next(iter(self._cache)), None)
        self._cache[key] = (time.monotonic(), results)
        return results

    @staticmethod
    def _explain(response) -> str:
        text = response.text
        if "quotaExceeded" in text or response.status_code == 429:
            return "Se acabaron las búsquedas de hoy en YouTube. Vuelven mañana."
        if response.status_code in (400, 401, 403):
            return ("YouTube rechazó la clave. Revisa MACAMI_YOUTUBE_API_KEY y que "
                    "YouTube Data API v3 esté activada.")
        return f"YouTube respondió con un error {response.status_code}."
