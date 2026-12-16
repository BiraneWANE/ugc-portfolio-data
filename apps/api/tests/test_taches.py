from datetime import date

from app.notify import SmtpConfig
from app.taches import alertes_cles, lire_expirations

SMTP = SmtpConfig(host="smtp.exemple.fr", sender="site@exemple.fr", recipient="creatrice@exemple.fr")


def test_lecture_des_dates():
    assert lire_expirations("Clé IA=2027-12-14; Brevo = 2027-12-01 ;") == [("Clé IA", date(2027, 12, 14)),
                                                                          ("Brevo", date(2027, 12, 1))]
    assert lire_expirations("Clé IA=bientôt") == []


def test_rappels_30_7_1_et_jour_meme():
    envoyes = []
    for jour in (date(2027, 11, 14), date(2027, 11, 20), date(2027, 12, 7), date(2027, 12, 13), date(2027, 12, 14)):
        alertes_cles(SMTP, lambda cfg, msg: envoyes.append(msg) or True, today=jour,
                     expirations="Clé IA Anthropic=2027-12-14", destinataire="birane@exemple.fr")
    sujets = [m["Subject"] for m in envoyes]
    assert sujets == ["Site : « Clé IA Anthropic » expire dans 30 jours", "Site : « Clé IA Anthropic » expire dans 7 jours",
                      "Site : « Clé IA Anthropic » expire demain", "Site : « Clé IA Anthropic » expire aujourd'hui"]
    assert envoyes[0]["To"] == "birane@exemple.fr"


def test_taches_de_nuit_protegees(client, monkeypatch):
    assert client.post("/taches/nuit").status_code == 404  # sans réglage, la route n'existe pas
    monkeypatch.setenv("TACHES_TOKEN", "jeton-de-test")
    assert client.post("/taches/nuit").status_code == 401
    assert client.post("/taches/nuit", headers={"X-Taches-Token": "mauvais"}).status_code == 401
    r = client.post("/taches/nuit", headers={"X-Taches-Token": "jeton-de-test"})
    assert r.status_code == 200
    assert r.json() == {"demandes_supprimees": 0, "alertes_droits": 0, "alertes_cles": 0}
