"""Réglages lus dans les variables d'environnement (jamais écrits dans le code)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


def lire_reglage(name: str, default: str = "") -> str:
    """Lit un réglage en enlevant les espaces et guillemets collés par erreur avec la valeur."""
    return os.getenv(name, default).strip().strip('"').strip("'").strip()


def _list(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    database_url: str = field(default_factory=lambda: lire_reglage("DATABASE_URL", "sqlite:///./local.db"))
    pricing_path: Path = field(
        default_factory=lambda: Path(lire_reglage("PRICING_PATH", str(REPO_ROOT / "apps/site/src/data/pricing.json")))
    )
    # Configuration de la créatrice par variables d'environnement (une installation par créatrice).
    # Vides : on lit les fichiers du site (pricing.json et site.json).
    pricing_json: str = field(default_factory=lambda: lire_reglage("PRICING_JSON", ""))
    themes_json: str = field(default_factory=lambda: lire_reglage("THEMES_JSON", ""))
    site_path: Path = field(
        default_factory=lambda: Path(lire_reglage("SITE_PATH", str(REPO_ROOT / "apps/site/src/data/site.json")))
    )
    allowed_origins: list[str] = field(
        default_factory=lambda: _list(lire_reglage("ALLOWED_ORIGINS", "http://localhost:4321"))
    )
    admin_token: str = field(default_factory=lambda: lire_reglage("ADMIN_TOKEN", ""))
    turnstile_secret: str = field(default_factory=lambda: lire_reglage("TURNSTILE_SECRET_KEY", ""))
    # En-tête fiable donnant l'adresse du visiteur : x-forwarded-for (Render), cf-connecting-ip
    # (service placé derrière Cloudflare) ou none (aucun proxy, en local).
    trusted_proxy_header: str = field(default_factory=lambda: lire_reglage("TRUSTED_PROXY_HEADER", "x-forwarded-for"))
    # Nombre de demandes autorisées par adresse IP sur la fenêtre ci-dessous.
    rate_limit: int = field(default_factory=lambda: int(lire_reglage("RATE_LIMIT", "5")))
    rate_window_seconds: int = field(default_factory=lambda: int(lire_reglage("RATE_WINDOW_SECONDS", "600")))
    bunny_api_key: str = field(default_factory=lambda: lire_reglage("BUNNY_API_KEY", ""))
    bunny_library_id: str = field(default_factory=lambda: lire_reglage("BUNNY_LIBRARY_ID", ""))
    bunny_cdn_hostname: str = field(default_factory=lambda: lire_reglage("BUNNY_CDN_HOSTNAME", ""))
    # Adresse fournie par Cloudflare Pages pour reconstruire le site après une publication.
    deploy_hook_url: str = field(default_factory=lambda: lire_reglage("DEPLOY_HOOK_URL", ""))
    # Cookies sécurisés (HTTPS) : à désactiver seulement en local.
    secure_cookies: bool = field(default_factory=lambda: lire_reglage("SECURE_COOKIES", "true").lower() == "true")
    # Durée de conservation d'une demande sans suite (CNIL : 3 ans après le dernier contact).
    retention_days: int = field(default_factory=lambda: int(lire_reglage("RETENTION_DAYS", "1095")))


def pricing_text(settings: Settings) -> str:
    return settings.pricing_json or settings.pricing_path.read_text(encoding="utf-8")


def load_pricing_for(settings: Settings) -> dict:
    import json

    return json.loads(pricing_text(settings))


def load_themes(settings: Settings) -> list[dict]:
    import json

    if settings.themes_json:
        return json.loads(settings.themes_json)
    try:
        return json.loads(settings.site_path.read_text(encoding="utf-8"))["themes"]
    except (OSError, KeyError, ValueError):
        return []


def get_settings() -> Settings:
    return Settings()
