"""Bunny Stream : création d'une vidéo et autorisation d'envoi direct depuis le navigateur.

La clé d'API reste sur le serveur. Le navigateur reçoit seulement une signature valable
une heure pour envoyer UN fichier précis (protocole TUS, envoi par morceaux qui reprend
en cas de coupure).
À confirmer lors du test du 15 décembre avec le vrai compte : adresses et en-têtes ci-dessous.
"""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass

import httpx

API = "https://video.bunnycdn.com"
TUS_ENDPOINT = "https://video.bunnycdn.com/tusupload"


@dataclass(frozen=True)
class BunnyConfig:
    api_key: str
    library_id: str
    cdn_hostname: str  # ex. vz-xxxxxxxx-xxx.b-cdn.net

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.library_id and self.cdn_hostname)


def create_video(cfg: BunnyConfig, title: str, client: httpx.Client | None = None) -> str:
    owns = client is None
    client = client or httpx.Client(timeout=15)
    try:
        r = client.post(f"{API}/library/{cfg.library_id}/videos", json={"title": title},
                        headers={"AccessKey": cfg.api_key, "Accept": "application/json"})
        r.raise_for_status()
        return r.json()["guid"]
    finally:
        if owns:
            client.close()


def delete_video(cfg: BunnyConfig, video_id: str, client: httpx.Client | None = None) -> None:
    owns = client is None
    client = client or httpx.Client(timeout=15)
    try:
        r = client.delete(f"{API}/library/{cfg.library_id}/videos/{video_id}", headers={"AccessKey": cfg.api_key})
        if r.status_code != 404:  # 404 : déjà supprimée chez Bunny, rien à faire
            r.raise_for_status()
    finally:
        if owns:
            client.close()


def upload_authorization(cfg: BunnyConfig, video_id: str, valid_seconds: int = 3600, now: float | None = None) -> dict:
    expire = int((now if now is not None else time.time()) + valid_seconds)
    signature = hashlib.sha256(f"{cfg.library_id}{cfg.api_key}{expire}{video_id}".encode()).hexdigest()
    return {
        "endpoint": TUS_ENDPOINT,
        "headers": {
            "AuthorizationSignature": signature,
            "AuthorizationExpire": str(expire),
            "VideoId": video_id,
            "LibraryId": cfg.library_id,
        },
    }


def public_urls(cfg: BunnyConfig, video_id: str) -> dict:
    base = f"https://{cfg.cdn_hostname}/{video_id}"
    return {"hls": f"{base}/playlist.m3u8", "poster": f"{base}/thumbnail.jpg", "mp4": f"{base}/play_720p.mp4"}
