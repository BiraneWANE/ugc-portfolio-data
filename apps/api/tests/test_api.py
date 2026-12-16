from datetime import datetime, timedelta, timezone

from sqlalchemy import update

from app.db import Demande, make_engine
from app.purge import purge


def test_sante(client):
    r = client.get("/sante")
    assert r.status_code == 200 and r.json() == {"etat": "ok"}
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["x-content-type-options"] == "nosniff"


def test_demande_enregistree_avec_prix_recalcule(client, demande, admin_headers):
    demande["total_eur"] = 1  # un navigateur malveillant ne peut pas imposer son prix
    r = client.post("/demandes", json=demande)
    assert r.status_code == 422  # champ inconnu refusé
    del demande["total_eur"]
    r = client.post("/demandes", json=demande)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["total_eur"] == 900
    liste = client.get("/admin/demandes", headers=admin_headers).json()
    assert len(liste) == 1 and liste[0]["total_eur"] == 900 and liste[0]["statut"] == "nouvelle"


def test_consentement_obligatoire(client, demande):
    demande["consentement"] = False
    assert client.post("/demandes", json=demande).status_code == 422


def test_format_inconnu(client, demande):
    demande["format"] = "gratuit"
    assert client.post("/demandes", json=demande).status_code == 422


def test_email_invalide(client, demande):
    demande["email"] = "pas-un-mail"
    assert client.post("/demandes", json=demande).status_code == 422


def test_champ_piege_rien_enregistre(client, demande, admin_headers):
    demande["pseudo"] = "robot"
    assert client.post("/demandes", json=demande).status_code == 201
    assert client.get("/admin/demandes", headers=admin_headers).json() == []


def test_limite_de_frequence(client, demande):
    codes = [client.post("/demandes", json=demande).status_code for _ in range(6)]
    assert codes[:5] == [201] * 5 and codes[5] == 429


def test_admin_protege(client):
    assert client.get("/admin/demandes").status_code == 401
    assert client.get("/admin/demandes", headers={"Authorization": "Bearer faux"}).status_code == 401


def test_admin_desactive_sans_jeton(settings, demande):
    from dataclasses import replace

    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app(replace(settings, admin_token=""))) as c:
        assert c.get("/admin/demandes", headers={"Authorization": "Bearer "}).status_code == 401


def test_changer_statut(client, demande, admin_headers):
    demande_id = client.post("/demandes", json=demande).json()["id"]
    r = client.patch(f"/admin/demandes/{demande_id}", json={"statut": "acceptee"}, headers=admin_headers)
    assert r.status_code == 200 and r.json()["statut"] == "acceptee"
    assert client.patch(f"/admin/demandes/{demande_id}", json={"statut": "nimporte"}, headers=admin_headers).status_code == 422
    assert client.patch("/admin/demandes/absente", json={"statut": "refusee"}, headers=admin_headers).status_code == 404


def test_cors_limite_au_site(client):
    ok = client.options("/demandes", headers={"Origin": "http://localhost:4321", "Access-Control-Request-Method": "POST"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:4321"
    ko = client.options("/demandes", headers={"Origin": "https://pirate.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in ko.headers


def test_purge(client, settings, demande, admin_headers):
    ids = [client.post("/demandes", json=demande).json()["id"] for _ in range(3)]
    for demande_id, statut in zip(ids, ["refusee", "sans_suite", "acceptee"]):
        client.patch(f"/admin/demandes/{demande_id}", json={"statut": statut}, headers=admin_headers)
    engine = make_engine(settings.database_url)
    old = datetime.now(timezone.utc) - timedelta(days=1200)
    with engine.begin() as conn:
        conn.execute(update(Demande).values(updated_at=old))
    assert purge(engine, retention_days=1095) == 2  # la demande acceptée est gardée
    restantes = client.get("/admin/demandes", headers=admin_headers).json()
    assert [d["statut"] for d in restantes] == ["acceptee"]


def test_mail_envoye_a_chaque_demande(client, demande):
    from app.notify import SmtpConfig

    envoyes = []
    client.app.state.smtp = SmtpConfig(host="smtp.exemple.fr", sender="site@exemple.fr", recipient="creatrice@exemple.fr",
                                       espace_url="https://api.exemple.fr/espace/")
    client.app.state.send_mail = lambda cfg, msg: envoyes.append(msg)
    assert client.post("/demandes", json=demande).status_code == 201
    assert len(envoyes) == 1
    corps = envoyes[0].get_content()
    assert envoyes[0]["Subject"] == "Nouvelle demande : Maison Exemple"
    assert "900 €" in corps and "https://api.exemple.fr/espace/" in corps
    assert "camille@exemple.fr" not in corps  # pas de données personnelles inutiles dans le mail


def test_pas_de_mail_sans_reglage(client, demande):
    envoyes = []
    client.app.state.send_mail = lambda cfg, msg: envoyes.append(msg)
    client.post("/demandes", json=demande)
    assert envoyes == []


def test_devis_pdf(client, demande, admin_headers):
    import io

    from pypdf import PdfReader

    demande["sur_devis"] = ["enfants"]
    demande_id = client.post("/demandes", json=demande).json()["id"]
    assert client.get(f"/admin/demandes/{demande_id}/devis.pdf").status_code == 401
    r = client.get(f"/admin/demandes/{demande_id}/devis.pdf", headers=admin_headers)
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    texte = PdfReader(io.BytesIO(r.content)).pages[0].extract_text()
    annee = __import__("datetime").date.today().year
    assert f"D-{annee}-001" in texte
    assert "Pack de 3 vidéos publicité" in texte and "810 €" in texte and "900 €" in texte
    assert "293 B" in texte and "Sur devis" in texte
    # Le même devis garde son numéro ; une autre demande prend le suivant.
    client.get(f"/admin/demandes/{demande_id}/devis.pdf", headers=admin_headers)
    autre = client.post("/demandes", json=demande).json()["id"]
    texte2 = PdfReader(io.BytesIO(client.get(f"/admin/demandes/{autre}/devis.pdf", headers=admin_headers).content)).pages[0].extract_text()
    assert f"D-{annee}-002" in texte2


def test_limite_non_contournable_par_entete(client, demande):
    # Un robot qui change l'en-tête à chaque envoi reste limité : seule la dernière adresse (ajoutée par l'hébergeur) compte.
    codes = []
    for i in range(6):
        entetes = {"X-Forwarded-For": f"10.0.0.{i}, 203.0.113.7", "CF-Connecting-IP": f"10.1.1.{i}"}
        codes.append(client.post("/demandes", json=demande, headers=entetes).status_code)
    assert codes[5] == 429


def test_nom_sur_une_seule_ligne(client, demande, admin_headers):
    # Un retour à la ligne dans le nom de la marque empêcherait le mail d'alerte de partir.
    demande["marque"] = "Marque\r\nBcc: pirate@exemple.fr"
    reponse = client.post("/demandes", json=demande)
    assert reponse.status_code == 201
    liste = client.get("/admin/demandes", headers=admin_headers).json()
    assert liste[0]["marque"] == "Marque Bcc: pirate@exemple.fr"


def test_reglages_nettoyes(monkeypatch):
    # Une valeur collée avec des espaces ou des guillemets en trop doit quand même marcher.
    from app.config import Settings
    monkeypatch.setenv("DATABASE_URL", '  "postgresql://u:p@hote/base?sslmode=require&channel_binding=require"   ')
    assert Settings().database_url == "postgresql://u:p@hote/base?sslmode=require&channel_binding=require"


def test_supprimer_demande(client, demande, admin_headers):
    client.post("/demandes", json=demande)
    d = client.get("/admin/demandes", headers=admin_headers).json()[0]
    assert client.delete(f"/admin/demandes/{d['id']}").status_code == 401
    assert client.delete(f"/admin/demandes/{d['id']}", headers=admin_headers).status_code == 204
    assert client.get("/admin/demandes", headers=admin_headers).json() == []
    assert client.delete(f"/admin/demandes/{d['id']}", headers=admin_headers).status_code == 404


def test_demande_avec_devis_anonymisee_numero_garde(client, demande, admin_headers):
    client.post("/demandes", json=demande)
    d = client.get("/admin/demandes", headers=admin_headers).json()[0]
    client.get(f"/admin/demandes/{d['id']}/devis.pdf", headers=admin_headers)
    client.patch(f"/admin/demandes/{d['id']}", json={"statut": "acceptee"}, headers=admin_headers)
    r = client.delete(f"/admin/demandes/{d['id']}", headers=admin_headers)
    assert r.status_code == 200 and r.json() == {"anonymisee": True}
    reste = client.get("/admin/demandes", headers=admin_headers).json()
    assert len(reste) == 1 and reste[0]["devis_numero"].endswith("-001")
    assert reste[0]["marque"] == "Demande effacée" and demande["email"] not in str(reste[0])


def test_numero_de_devis_jamais_reutilise(client, demande, admin_headers):
    for _ in range(3):
        client.post("/demandes", json=demande)
    ids = [d["id"] for d in client.get("/admin/demandes", headers=admin_headers).json()]
    for i in ids[:2]:
        client.get(f"/admin/demandes/{i}/devis.pdf", headers=admin_headers)
    # La demande effacée garde son numéro 001 ; le devis suivant prend bien le numéro 003.
    client.delete(f"/admin/demandes/{ids[0]}", headers=admin_headers)
    client.get(f"/admin/demandes/{ids[2]}/devis.pdf", headers=admin_headers)
    numeros = sorted(d["devis_numero"][-3:] for d in client.get("/admin/demandes", headers=admin_headers).json())
    assert numeros == ["001", "002", "003"]


def test_mail_indique_le_tri_propose(client, demande):
    from app.notify import SmtpConfig

    envoyes = []
    client.app.state.smtp = SmtpConfig(host="smtp.exemple.fr", sender="site@exemple.fr", recipient="creatrice@exemple.fr")
    client.app.state.send_mail = lambda cfg, msg: envoyes.append(msg)
    demande["message"] = "Trois vidéos de notre bougie dans un salon cosy, pour Instagram, urgent."
    client.post("/demandes", json=demande)
    assert "Tri proposé (à vérifier) : Maison, urgente" in envoyes[0].get_content()
