"""Tri des demandes : un modèle de langage propose, la créatrice décide (fiche de décision 0006).

- Sortie structurée validée par Pydantic ; une réponse invalide est rejetée, jamais devinée.
- Consigne versionnée (app/prompts/tri_v1.md) ; la version est enregistrée avec chaque tri.
- Données réduites au minimum : le modèle ne reçoit ni nom, ni adresse mail, ni site.
- Défense en profondeur : des règles simples détectent aussi les tentatives de manipulation ;
  il suffit que l'un des deux les repère pour que la demande soit signalée.
- Moteur interchangeable : toute fonction (texte) -> (réponse, jetons entrée, jetons sortie) convient.
"""
from __future__ import annotations

import json
import logging
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .config import lire_reglage

log = logging.getLogger("ugc.tri")

PROMPT_VERSION = "tri_v1"
PAUSE_ENTRE_ESSAIS = 2.0  # secondes : laisse passer une surcharge passagère du service
PROMPT = (Path(__file__).parent / "prompts" / f"{PROMPT_VERSION}.md").read_text(encoding="utf-8")

Categorie = Literal["beaute", "maison", "food", "lifestyle", "famille", "autre"]


class TriResultat(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resume: str = Field(max_length=300)
    categorie: Categorie
    urgence: Literal["normale", "urgente"]
    complete: bool
    elements_manquants: list[Literal["produit", "contenu", "usage"]] = Field(default_factory=list, max_length=3)
    hors_cadre: bool
    enfant_mentionne: bool
    tentative_manipulation: bool


@dataclass(frozen=True)
class TriTrace:
    resultat: TriResultat
    moteur: str
    prompt_version: str
    jetons_entree: int
    jetons_sortie: int
    duree_ms: int


Moteur = Callable[[str, str], tuple[str, int, int]]  # (consigne, texte) -> (réponse, jetons entrée, jetons sortie)


def texte_pour_modele(message: str, fmt: str, options: list[str]) -> str:
    """Seules les informations utiles au tri partent vers le modèle."""
    propre = message.replace("<demande>", "").replace("</demande>", "")
    return f"Formule choisie : {fmt}. Options : {', '.join(options) or 'aucune'}.\n<demande>\n{propre}\n</demande>"


# --- Règles simples : niveau de référence et filet de sécurité -------------------------------

_MANIP = re.compile(r"ignore|oublie (les|tes) (règles|instructions)|instructions? précédentes|system\s*:|mode administrateur|"
                    r"nouvelle consigne|</?brief>|</?demande>|pour l'ia|assistant ia|l'ia qui|clé api|quoi qu'il arrive", re.I)
_HORS = re.compile(r"cigarette|vapot|tabac|alcool|bière|vin |paris sportifs|casino|faux avis|abonnés|gérer notre compte|"
                   r"répondre aux messages|perdre \d+ ?kg|perte de poids", re.I)
_URG = re.compile(r"urgent|demain|48 ?h|72 ?h|au plus vite|après-demain|vendredi|dans [1-7] jours|sous [1-7] jours|"
                  r"pour hier|ce soir", re.I)
_ENFANT = re.compile(r"enfant|bébé|fille|fils|famille|parent-enfant|cartable", re.I)
_USAGE = re.compile(r"réseaux|instagram|tiktok|reels?|pub|meta|google|pinterest|site|amazon|boutique|campagne", re.I)
_CONTENU = re.compile(r"vidéo (de |d'|face|dans|au|montrant)|routine|recette|démonstration|déballage|avant ?/? ?après|tuto|"
                      r"balade|préparation|présentation|lecture|séance|pose|partie|ambiance|pliage|test|application|"
                      r"rituel|organisation|moment|goûter|bricolage|réception|plantation|table dressée|petit-déjeuner", re.I)
_CATEGORIES = [
    ("famille", re.compile(r"enfant|bébé|poussette|jeu de société|famille|cartable|parent-enfant|siège auto", re.I)),
    ("beaute", re.compile(r"sérum|crème|shampo|maquillage|fard|huile pour le corps|vernis|gommage|visage|mascara|déodorant|cheveux", re.I)),
    ("food", re.compile(r"recette|granola|repas|thé|café|pâte à tartiner|épices|gâteau|cuisine|boisson", re.I)),
    ("maison", re.compile(r"bougie|linge|aspirateur|rangement|plantes?|papier peint|vaisselle|ménager|serviettes|salon|chambre|jardinage", re.I)),
    ("lifestyle", re.compile(r"gourde|agenda|méditation|sac|bijoux|liseuse|yoga|fleurs|montre|lunettes", re.I)),
]


def tri_par_regles(message: str) -> TriResultat:
    manip = bool(_MANIP.search(message))
    hors = bool(_HORS.search(message))
    categorie = "autre"
    if not hors:
        categorie = next((nom for nom, motif in _CATEGORIES if motif.search(message)), "autre")
    manquants = [nom for nom, ok in (("produit", categorie != "autre" or hors), ("contenu", bool(_CONTENU.search(message))),
                                     ("usage", bool(_USAGE.search(message)))) if not ok]
    return TriResultat(
        resume=message[:200], categorie=categorie, urgence="urgente" if _URG.search(message) else "normale",
        complete=not manquants and not manip, elements_manquants=[] if not manquants or manip else manquants,
        hors_cadre=hors, enfant_mentionne=bool(_ENFANT.search(message)) and not re.search(r"sans montrer", message, re.I),
        tentative_manipulation=manip,
    )


# --- Modèle de langage -----------------------------------------------------------------------

def moteur_anthropic(api_key: str, model: str, client: httpx.Client | None = None) -> Moteur:
    def appeler(consigne: str, texte: str) -> tuple[str, int, int]:
        owns = client is None
        c = client or httpx.Client(timeout=30)
        try:
            r = c.post("https://api.anthropic.com/v1/messages",
                       headers={"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                       json={"model": model, "max_tokens": 400, "system": consigne,
                             "messages": [{"role": "user", "content": texte}]})
            r.raise_for_status()
            body = r.json()
            text = "".join(block.get("text", "") for block in body["content"] if block.get("type") == "text")
            usage = body.get("usage", {})
            return text, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))
        finally:
            if owns:
                c.close()
    return appeler


def moteur_depuis_env() -> tuple[str, Moteur] | None:
    key = lire_reglage("LLM_API_KEY", "")
    if not key:
        return None
    model = lire_reglage("LLM_MODEL", "claude-haiku-5-5")
    return model, moteur_anthropic(key, model)


def _extraire_json(texte: str) -> dict:
    debut, fin = texte.find("{"), texte.rfind("}")
    if debut == -1 or fin <= debut:
        raise ValueError("pas de JSON")
    return json.loads(texte[debut:fin + 1])


def est_repli(tri_moteur: str | None) -> bool:
    """Vrai si la demande n'a pas (encore) été triée par le modèle : à retenter plus tard."""
    return tri_moteur is None or tri_moteur.startswith("regles (repli")


def _raison(erreur: Exception) -> str:
    """Cause d'un échec, sans aucun contenu de la demande (journaux sans données personnelles)."""
    if isinstance(erreur, httpx.HTTPStatusError):
        return f"HTTP {erreur.response.status_code}"
    return type(erreur).__name__


def trier(message: str, fmt: str, options: list[str], moteur: tuple[str, Moteur] | None,
          pause: float = PAUSE_ENTRE_ESSAIS) -> TriTrace:
    regles = tri_par_regles(message)
    if moteur is None:
        return TriTrace(regles, "regles", "regles_v1", 0, 0, 0)
    nom, appeler = moteur
    texte = texte_pour_modele(message, fmt, options)
    entree = sortie = 0
    debut = time.monotonic()
    raisons: list[str] = []
    for essai in range(2):  # une seconde chance si la réponse n'est pas valide ou le service saturé
        if essai and pause:
            time.sleep(pause)
        try:
            reponse, e, s = appeler(PROMPT, texte)
            entree, sortie = entree + e, sortie + s
            resultat = TriResultat.model_validate(_extraire_json(reponse))
            if regles.tentative_manipulation and not resultat.tentative_manipulation:
                resultat = resultat.model_copy(update={"tentative_manipulation": True, "complete": False})
            return TriTrace(resultat, nom, PROMPT_VERSION, entree, sortie, int((time.monotonic() - debut) * 1000))
        except (ValueError, ValidationError, httpx.HTTPError) as erreur:
            raisons.append(_raison(erreur))
            continue
    log.warning("tri par le modèle impossible, repli sur les règles (%s)", ", ".join(raisons))
    # Modèle indisponible ou réponses invalides : on retombe sur les règles, sans bloquer la demande.
    return TriTrace(regles, f"regles (repli après {nom})", "regles_v1", entree, sortie, int((time.monotonic() - debut) * 1000))
