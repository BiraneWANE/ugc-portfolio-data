import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

ADMIN = "jeton-de-test-factice-assez-long-0123456789"


@pytest.fixture
def settings(tmp_path):
    return Settings(database_url=f"sqlite:///{tmp_path/'test.db'}", admin_token=ADMIN,
                    turnstile_secret="", rate_limit=5, rate_window_seconds=600,
                    allowed_origins=["http://localhost:4321"], secure_cookies=False,
                    bunny_api_key="cle-factice", bunny_library_id="123", bunny_cdn_hostname="vz-test.b-cdn.net")


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as c:
        yield c


@pytest.fixture
def admin_headers():
    return {"Authorization": f"Bearer {ADMIN}"}


@pytest.fixture
def demande():
    """Demande factice (aucune vraie marque, aucune vraie personne)."""
    return {
        "marque": "Maison Exemple",
        "contact": "Camille Test",
        "email": "camille@exemple.fr",
        "site_marque": "https://exemple.fr",
        "format": "publicite",
        "quantite": 3,
        "options": ["express"],
        "sur_devis": [],
        "message": "Trois vidéos pour lancer notre nouvelle bougie.",
        "consentement": True,
    }


@pytest.fixture
def compte(settings, monkeypatch):
    """Crée un compte factice et renvoie (email, mot de passe, clé TOTP)."""
    from app import users

    monkeypatch.setattr(users, "get_settings", lambda: settings)
    secret = users.ajouter("creatrice@exemple.fr", "creatrice", "mot-de-passe-factice-123")
    return "creatrice@exemple.fr", "mot-de-passe-factice-123", secret
