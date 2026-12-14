from datetime import date, timedelta

from app.db import make_engine
from app.notify import SmtpConfig
from app.suivi import ajouter_mois, alertes_droits


def test_ajouter_mois():
    assert ajouter_mois(date(2026, 12, 18), 12) == date(2027, 12, 18)
    assert ajouter_mois(date(2027, 1, 31), 1) == date(2027, 2, 28)
    assert ajouter_mois(date(2028, 2, 29), 12) == date(2029, 2, 28)


def test_livraison_et_droits(client, demande, admin_headers):
    pub = client.post("/demandes", json=demande).json()["id"]
    demande["format"] = "organique"
    orga = client.post("/demandes", json=demande).json()["id"]
    jour = date.today() - timedelta(days=340)
    r = client.post(f"/admin/demandes/{pub}/livraison", json={"livree_le": jour.isoformat()}, headers=admin_headers)
    assert r.status_code == 200 and r.json()["droits_fin"] == ajouter_mois(jour, 12).isoformat()
    r = client.post(f"/admin/demandes/{orga}/livraison", json={"livree_le": jour.isoformat()}, headers=admin_headers)
    assert r.json()["droits_fin"] is None
    futur = (date.today() + timedelta(days=10)).isoformat()
    assert client.post(f"/admin/demandes/{pub}/livraison", json={"livree_le": futur}, headers=admin_headers).status_code == 422
    droits = client.get("/admin/droits", headers=admin_headers).json()
    assert len(droits) == 1 and 0 <= droits[0]["jours_restants"] <= 30


def test_alerte_envoyee_une_seule_fois(client, settings, demande, admin_headers):
    pub = client.post("/demandes", json=demande).json()["id"]
    client.post(f"/admin/demandes/{pub}/livraison", json={"livree_le": (date.today() - timedelta(days=345)).isoformat()}, headers=admin_headers)
    engine = make_engine(settings.database_url)
    smtp = SmtpConfig(host="smtp.exemple.fr", sender="site@exemple.fr", recipient="creatrice@exemple.fr")
    envoyes = []
    envoyer = lambda cfg, msg: envoyes.append(msg) or True
    assert alertes_droits(engine, smtp, envoyer) == 1
    assert "Maison Exemple" in envoyes[0]["Subject"]
    assert alertes_droits(engine, smtp, envoyer) == 0


def test_tableau(client, demande, admin_headers):
    ids = [client.post("/demandes", json=demande).json()["id"] for _ in range(3)]
    client.patch(f"/admin/demandes/{ids[0]}", json={"statut": "acceptee"}, headers=admin_headers)
    client.patch(f"/admin/demandes/{ids[1]}", json={"statut": "refusee"}, headers=admin_headers)
    t = client.get("/admin/tableau", headers=admin_headers).json()
    assert t["demandes"] == 3 and t["chiffre_affaires_accepte"] == 900 and t["taux_acceptation"] == 0.5
    assert t["par_formule"] == {"publicite": 3}
    assert client.get("/admin/tableau").status_code == 401
