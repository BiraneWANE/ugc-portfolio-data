"""Tâches de nuit, lancées par le service lui-même (il a les réglages d'envoi de mail).

GitHub Actions appelle chaque nuit POST /taches/nuit avec le jeton TACHES_TOKEN. Le service :
1. supprime les demandes anciennes (RGPD, voir app/purge.py) ;
2. prévient la créatrice 30 jours avant la fin des droits d'une vidéo (voir app/suivi.py) ;
3. prévient la personne qui entretient le site avant l'expiration d'une clé (IA, mail, vidéos…).

Dates des clés : réglage CLES_EXPIRATIONS, par exemple
    Clé IA Anthropic=2027-12-14; Clé Brevo (mails)=2027-12-14
Destinataire : MAINTENANCE_EMAIL (à défaut, NOTIFY_TO).
"""
from __future__ import annotations

import hmac
import logging
from datetime import date

from fastapi import APIRouter, Header, HTTPException, Request, status

from . import notify
from .config import lire_reglage
from .purge import purge
from .suivi import alertes_droits

log = logging.getLogger("ugc.taches")
router = APIRouter()

RAPPELS_JOURS = (30, 7, 1, 0)  # rappels 30 jours, 7 jours et la veille avant l'expiration, puis le jour même


def lire_expirations(valeur: str) -> list[tuple[str, date]]:
    """« Nom=AAAA-MM-JJ; Nom=AAAA-MM-JJ » -> [(nom, date)]. Une ligne mal écrite est ignorée et signalée."""
    cles = []
    for morceau in valeur.split(";"):
        if not morceau.strip():
            continue
        nom, _, jour = morceau.partition("=")
        try:
            cles.append((nom.strip(), date.fromisoformat(jour.strip())))
        except ValueError:
            log.warning("CLES_EXPIRATIONS : date illisible pour « %s »", nom.strip())
    return cles


def alertes_cles(smtp: notify.SmtpConfig, send=notify.send, today: date | None = None,
                 expirations: str | None = None, destinataire: str | None = None) -> int:
    today = today or date.today()
    expirations = lire_reglage("CLES_EXPIRATIONS", "") if expirations is None else expirations
    destinataire = destinataire or lire_reglage("MAINTENANCE_EMAIL", "") or smtp.recipient
    envoyees = 0
    for nom, fin in lire_expirations(expirations):
        reste = (fin - today).days
        if reste not in RAPPELS_JOURS:
            continue
        msg = notify.EmailMessage()
        quand = "aujourd'hui" if reste == 0 else ("demain" if reste == 1 else f"dans {reste} jours")
        msg["Subject"] = f"Site : « {nom} » expire {quand}"
        msg["From"], msg["To"] = smtp.sender, destinataire
        msg.set_content(
            f"Bonjour,\n\nLa clé « {nom} » du site expire le {fin.strftime('%d/%m/%Y')} ({quand}).\n"
            "Créez une nouvelle clé chez le fournisseur, collez-la dans les réglages du service (Render), "
            "puis mettez à jour la date dans le réglage CLES_EXPIRATIONS.\n"
            "Marche à suivre : docs/renouveler-les-cles.md\n")
        if send(smtp, msg):
            envoyees += 1
    return envoyees


@router.post("/taches/nuit")
def taches_de_nuit(request: Request, x_taches_token: str | None = Header(default=None)) -> dict:
    attendu = lire_reglage("TACHES_TOKEN", "")
    if not attendu:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")
    if not x_taches_token or not hmac.compare_digest(attendu.encode(), x_taches_token.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Jeton invalide.")
    app = request.app
    engine = app.state.engine
    smtp = app.state.smtp
    resultat = {
        "demandes_supprimees": purge(engine, app.state.settings.retention_days),
        "alertes_droits": alertes_droits(engine, smtp, app.state.send_mail),
        "alertes_cles": alertes_cles(smtp, app.state.send_mail),
    }
    log.info("tâches de nuit : %s", resultat)
    return resultat
