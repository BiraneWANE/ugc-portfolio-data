import time

from app.auth import hash_password, totp_code, verify_password, verify_totp

ESPACE = {"X-Espace": "1"}


def test_mot_de_passe_hache():
    stored = hash_password("secret-tres-long")
    assert "secret-tres-long" not in stored
    assert verify_password("secret-tres-long", stored)
    assert not verify_password("autre", stored)


def test_totp_reference_rfc6238():
    # Vecteur de test officiel (RFC 6238, SHA-1, T = 59 s) : 94287082 -> 6 derniers chiffres.
    secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # "12345678901234567890" en base32
    assert totp_code(secret, at=59) == "287082"
    assert verify_totp(secret, "287082", at=59)
    assert not verify_totp(secret, "000000", at=59)
    assert not verify_totp(secret, "abc", at=59)


def connecter(client, compte):
    email, pw, secret = compte
    return client.post("/admin/connexion", json={"email": email, "mot_de_passe": pw, "code": totp_code(secret)})


def test_connexion_et_session(client, compte):
    assert client.get("/admin/moi").status_code == 401
    r = connecter(client, compte)
    assert r.status_code == 204
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert client.get("/admin/moi").json()["role"] == "creatrice"
    assert client.post("/admin/deconnexion").status_code == 204
    assert client.get("/admin/moi").status_code == 401


def test_mauvais_code_refuse(client, compte):
    email, pw, _ = compte
    r = client.post("/admin/connexion", json={"email": email, "mot_de_passe": pw, "code": "000000"})
    assert r.status_code == 401
    r = client.post("/admin/connexion", json={"email": "inconnue@exemple.fr", "mot_de_passe": pw, "code": "123456"})
    assert r.status_code == 401 and r.json()["detail"] == "Identifiants ou code incorrects."


def test_limite_essais_connexion(client, compte):
    email, _, _ = compte
    codes = [client.post("/admin/connexion", json={"email": email, "mot_de_passe": "faux", "code": "000000"}).status_code
             for _ in range(6)]
    assert codes[-1] == 429


def test_modification_sans_entete_refusee(client, compte, monkeypatch):
    connecter(client, compte)
    client.app.state.bunny_create = lambda cfg, title: "vid-1"
    r = client.post("/admin/videos", json={"titre": "Routine", "theme": "beaute"})
    assert r.status_code == 403  # protection contre les requêtes venues d'un autre site


def test_parcours_video(client, compte):
    connecter(client, compte)
    client.app.state.bunny_create = lambda cfg, title: "11111111-2222-3333-4444-555555555555"
    supprimees = []
    client.app.state.bunny_delete = lambda cfg, vid: supprimees.append(vid)

    r = client.post("/admin/videos", json={"titre": "Routine du matin", "marque": "Marque A", "theme": "beaute"}, headers=ESPACE)
    assert r.status_code == 201, r.text
    body = r.json()
    vid = body["video"]["id"]
    entetes = body["envoi"]["headers"]
    assert entetes["VideoId"] == vid and entetes["LibraryId"] == "123" and len(entetes["AuthorizationSignature"]) == 64
    assert "cle-factice" not in r.text  # la clé Bunny ne sort jamais du serveur

    assert client.get("/videos").json() == []  # pas encore publiée
    assert client.patch(f"/admin/videos/{vid}", json={"publiee": True}, headers=ESPACE).status_code == 200
    publiques = client.get("/videos").json()
    assert publiques[0]["title"] == "Routine du matin"
    assert publiques[0]["hls"] == f"https://vz-test.b-cdn.net/{vid}/playlist.m3u8"

    assert client.delete(f"/admin/videos/{vid}", headers=ESPACE).status_code == 204
    assert supprimees == [vid] and client.get("/videos").json() == []


def test_enfant_visible_exige_accord(client, compte):
    connecter(client, compte)
    client.app.state.bunny_create = lambda cfg, title: "vid-enfant"
    client.post("/admin/videos", json={"titre": "Jeu", "theme": "famille", "enfant_visible": True}, headers=ESPACE)
    r = client.patch("/admin/videos/vid-enfant", json={"publiee": True}, headers=ESPACE)
    assert r.status_code == 409
    assert client.get("/videos").json() == []
    r = client.patch("/admin/videos/vid-enfant", json={"publiee": True, "accord_parents": True}, headers=ESPACE)
    assert r.status_code == 200 and r.json()["publiee"] is True


def test_theme_invalide(client, compte):
    connecter(client, compte)
    r = client.post("/admin/videos", json={"titre": "X", "theme": "<script>"}, headers=ESPACE)
    assert r.status_code == 422


def test_bunny_non_configure(settings, compte):
    from dataclasses import replace

    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app(replace(settings, bunny_api_key=""))) as c:
        connecter(c, compte)
        assert c.post("/admin/videos", json={"titre": "X", "theme": "food"}, headers=ESPACE).status_code == 503


def test_config_themes(client, compte):
    connecter(client, compte)
    themes = client.get("/admin/config").json()["themes"]
    assert {"id": "beaute", "label": "Beauté et soin"} in themes


def test_config_par_variables(settings, compte, demande):
    import json
    from dataclasses import replace

    from fastapi.testclient import TestClient

    from app.main import create_app

    grille = {"currency": "EUR", "packSize": 3, "packDiscount": 0.2,
              "formats": [{"id": "organique", "label": "Organique", "price": 100, "details": ""}], "options": [], "onQuote": []}
    autre = replace(settings, pricing_json=json.dumps(grille), themes_json='[{"id": "mode", "label": "Mode"}]')
    with TestClient(create_app(autre)) as c:
        demande.update(format="organique", options=[], quantite=3)
        assert c.post("/demandes", json=demande).json()["total_eur"] == 240
        connecter(c, compte)
        assert c.get("/admin/config").json()["themes"] == [{"id": "mode", "label": "Mode"}]


def test_lien_de_reconstruction_mal_colle_ne_bloque_pas(client, compte, monkeypatch):
    """Un DEPLOY_HOOK_URL mal collé (guillemets, commande curl…) ne doit jamais empêcher de publier."""
    import dataclasses

    import httpx

    from app import admin

    def faux_post(url, **_):  # aucun appel réseau pendant les tests
        httpx.URL(url)  # lève InvalidURL comme en vrai si l'adresse est mal formée
        raise httpx.ConnectError("hébergeur injoignable")

    monkeypatch.setattr(admin.httpx, "post", faux_post)
    connecter(client, compte)
    client.app.state.bunny_create = lambda cfg, title: "vid-hook"
    client.post("/admin/videos", json={"titre": "Test", "theme": "beaute"}, headers=ESPACE)
    for mauvais in ['curl -d "" "https://exemple.invalid/hook"', "pas une adresse", '  "https://exemple.invalid/x"  ']:
        client.app.state.settings = dataclasses.replace(client.app.state.settings, deploy_hook_url=mauvais)
        r = client.patch("/admin/videos/vid-hook", json={"publiee": True}, headers=ESPACE)
        assert r.status_code == 200, (mauvais, r.text)


def test_reinitialiser_compte(client, compte, settings, monkeypatch):
    """Nouvelle clé : l'ancienne ne marche plus, les sessions ouvertes sont fermées."""
    from app import users

    email, _, ancienne_cle = compte
    assert connecter(client, compte).status_code == 204
    assert client.get("/admin/moi").status_code == 200

    monkeypatch.setattr(users, "get_settings", lambda: settings)
    nouvelle_cle = users.reinitialiser(email, "nouveau-mot-de-passe-456")
    assert nouvelle_cle != ancienne_cle
    assert client.get("/admin/moi").status_code == 401  # session fermée

    ancien = client.post("/admin/connexion", json={"email": email, "mot_de_passe": "nouveau-mot-de-passe-456",
                                                   "code": totp_code(ancienne_cle)})
    assert ancien.status_code == 401
    neuf = client.post("/admin/connexion", json={"email": email, "mot_de_passe": "nouveau-mot-de-passe-456",
                                                 "code": totp_code(nouvelle_cle)})
    assert neuf.status_code == 204


def test_echec_suppression_bunny_garde_la_fiche(client, compte):
    import httpx

    connecter(client, compte)
    client.app.state.bunny_create = lambda cfg, title: "vid-panne"

    def panne(cfg, vid):
        raise httpx.ConnectError("Bunny injoignable")
    client.app.state.bunny_delete = panne
    client.post("/admin/videos", json={"titre": "Essai", "theme": "beaute"}, headers=ESPACE)
    r = client.delete("/admin/videos/vid-panne", headers=ESPACE)
    assert r.status_code == 502 and "Réessayez" in r.json()["detail"]
    assert [v["id"] for v in client.get("/admin/videos", headers=ESPACE).json()] == ["vid-panne"]


def test_suppression_bunny_verifie_la_reponse():
    import httpx
    import pytest
    from app import bunny

    cfg = bunny.BunnyConfig(library_id="1", api_key="k", cdn_hostname="x")
    for code, ok in ((200, True), (404, True), (401, False)):
        client = httpx.Client(transport=httpx.MockTransport(lambda req, c=code: httpx.Response(c)))
        if ok:
            bunny.delete_video(cfg, "v", client)
        else:
            with pytest.raises(httpx.HTTPStatusError):
                bunny.delete_video(cfg, "v", client)
