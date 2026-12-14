"""Suivi des droits d'utilisation et tableau de bord de l'activité."""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from . import notify
from .admin import current_user, get_db
from .db import Demande
from .config import load_pricing_for

ALERTE_JOURS = 30
router = APIRouter(dependencies=[Depends(current_user)])


def ajouter_mois(jour: date, mois: int) -> date:
    annee, m = divmod(jour.month - 1 + mois, 12)
    annee += jour.year
    m += 1
    for d in (jour.day, 30, 29, 28):
        try:
            return date(annee, m, d)
        except ValueError:
            continue
    raise ValueError(jour)


def fin_des_droits(pricing: dict, fmt: str, livree_le: date) -> date | None:
    """Formules publicité et sans montage : droits de 12 mois. Organique : pas de publicité payante, pas d'échéance."""
    chosen = next((f for f in pricing["formats"] if f["id"] == fmt), None)
    if chosen and (chosen.get("ads") or fmt == "sans-montage"):
        return ajouter_mois(livree_le, 12)
    return None


class LivraisonIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    livree_le: date


@router.post("/demandes/{demande_id}/livraison")
def enregistrer_livraison(demande_id: str, payload: LivraisonIn, request: Request, db: Session = Depends(get_db)) -> dict:
    demande = db.get(Demande, demande_id)
    if demande is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Demande introuvable.")
    if payload.livree_le > date.today() + timedelta(days=1):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "La date de livraison ne peut pas être dans le futur.")
    pricing = load_pricing_for(request.app.state.settings)
    demande.livree_le = payload.livree_le
    demande.droits_fin = fin_des_droits(pricing, demande.format, payload.livree_le)
    demande.alerte_droits_envoyee = False
    demande.statut = "acceptee"
    db.commit()
    return {"id": demande.id, "livree_le": demande.livree_le, "droits_fin": demande.droits_fin}


@router.get("/droits")
def droits(db: Session = Depends(get_db)) -> list[dict]:
    today = date.today()
    rows = db.scalars(select(Demande).where(Demande.droits_fin.is_not(None)).order_by(Demande.droits_fin))
    return [{"id": d.id, "marque": d.marque, "format": d.format, "livree_le": d.livree_le, "droits_fin": d.droits_fin,
             "jours_restants": (d.droits_fin - today).days} for d in rows]


@router.get("/tableau")
def tableau(db: Session = Depends(get_db)) -> dict:
    demandes = list(db.scalars(select(Demande)))
    par_statut = Counter(d.statut for d in demandes)
    acceptees = [d for d in demandes if d.statut == "acceptee"]
    traitees = [d for d in demandes if d.statut in ("acceptee", "refusee", "sans_suite")]
    par_mois = Counter(_mois(d.created_at) for d in demandes)
    today = date.today()
    return {
        "demandes": len(demandes),
        "par_statut": dict(par_statut),
        "chiffre_affaires_accepte": sum(d.total_eur for d in acceptees),
        "panier_moyen": round(sum(d.total_eur for d in acceptees) / len(acceptees)) if acceptees else 0,
        "taux_acceptation": round(len(acceptees) / len(traitees), 3) if traitees else None,
        "par_mois": dict(sorted(par_mois.items())),
        "par_formule": dict(Counter(d.format for d in demandes)),
        "droits_bientot_finis": sum(1 for d in demandes if d.droits_fin and 0 <= (d.droits_fin - today).days <= ALERTE_JOURS),
    }


def _mois(value: datetime) -> str:
    return value.strftime("%Y-%m")


def alertes_droits(engine: Engine, smtp: notify.SmtpConfig, send=notify.send, today: date | None = None) -> int:
    """À lancer chaque nuit : prévient la créatrice 30 jours avant la fin des droits d'une vidéo."""
    today = today or date.today()
    limite = today + timedelta(days=ALERTE_JOURS)
    envoyees = 0
    with Session(engine) as db:
        rows = db.scalars(select(Demande).where(Demande.droits_fin.is_not(None), Demande.droits_fin <= limite,
                                                Demande.droits_fin >= today, Demande.alerte_droits_envoyee.is_(False)))
        for d in rows:
            msg = notify.EmailMessage()
            msg["Subject"] = f"Droits bientôt terminés : {d.marque}"
            msg["From"], msg["To"] = smtp.sender, smtp.recipient
            msg.set_content(
                f"Bonjour,\n\nLes droits d'utilisation des vidéos livrées à {d.marque} se terminent le "
                f"{d.droits_fin.strftime('%d/%m/%Y')}.\nC'est le bon moment pour proposer une prolongation.\n")
            if send(smtp, msg):
                d.alerte_droits_envoyee = True
                envoyees += 1
        db.commit()
    return envoyees
