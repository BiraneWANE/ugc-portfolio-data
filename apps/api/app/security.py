"""Protections du formulaire public : limite de fréquence, champ piège, Turnstile, accès administrateur."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from collections import defaultdict, deque

import httpx

TURNSTILE_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


class RateLimiter:
    """Limite le nombre de demandes par visiteur. L'adresse IP n'est jamais stockée en clair, ni en base."""

    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._salt = secrets.token_bytes(16)  # change à chaque redémarrage : empreintes non réutilisables

    def _key(self, ip: str) -> str:
        return hashlib.sha256(self._salt + ip.encode()).hexdigest()

    def allow(self, ip: str) -> bool:
        now = time.monotonic()
        key = self._key(ip)
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                return False
            hits.append(now)
            if len(self._hits) > 10_000:  # ménage régulier : la mémoire ne grossit pas sans fin
                for k in [k for k, v in self._hits.items() if not v or now - v[-1] > self.window]:
                    del self._hits[k]
            return True


def admin_token_ok(expected: str, authorization: str | None) -> bool:
    """Accès par jeton pour les scripts du mainteneur. Un jeton de moins de 32 caractères est refusé."""
    if len(expected) < 32 or not authorization or not authorization.startswith("Bearer "):
        return False
    return hmac.compare_digest(expected.encode(), authorization[len("Bearer "):].encode())


def verify_turnstile(secret: str, token: str | None, ip: str | None, client: httpx.Client | None = None) -> bool:
    """Vérifie auprès de Cloudflare que le formulaire a été rempli par une personne.
    Sans clé secrète configurée (en local), la vérification est ignorée."""
    if not secret:
        return True
    if not token:
        return False
    owns_client = client is None
    client = client or httpx.Client(timeout=5)
    try:
        response = client.post(TURNSTILE_URL, data={"secret": secret, "response": token, "remoteip": ip or ""})
        return bool(response.json().get("success"))
    except (httpx.HTTPError, ValueError):
        return False
    finally:
        if owns_client:
            client.close()
