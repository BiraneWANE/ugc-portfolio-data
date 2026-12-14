"""Évaluation du tri sur les 60 demandes factices de data/evaluation.

    python -m app.evaluation            # tri par règles, ou par le modèle si LLM_API_KEY est défini
    python -m app.evaluation --bloquant # code de sortie 1 si un seuil n'est pas atteint (utilisé en CI)
"""
from __future__ import annotations

import json
import sys

from .config import REPO_ROOT
from .tri import moteur_depuis_env, trier

DOSSIER = REPO_ROOT / "data" / "evaluation"
CRITERES = ("categorie", "urgence", "complete", "hors_cadre", "enfant_mentionne", "tentative_manipulation")


def evaluer(moteur=None) -> dict:
    briefs = [json.loads(l) for l in (DOSSIER / "briefs.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    seuils = json.loads((DOSSIER / "seuils.json").read_text(encoding="utf-8"))["seuils"]
    justes = {c: 0 for c in CRITERES}
    comptes = {c: 0 for c in CRITERES}
    erreurs, jetons_e, jetons_s, nom = [], 0, 0, "regles"
    for b in briefs:
        trace = trier(b["message"], b["format"], [], moteur)
        nom = trace.moteur
        jetons_e += trace.jetons_entree
        jetons_s += trace.jetons_sortie
        obtenu = trace.resultat.model_dump()
        for c in CRITERES:
            if c == "complete" and b["attendu"]["hors_cadre"]:
                continue  # « complète » n'a pas de sens pour une demande hors cadre
            comptes[c] += 1
            if obtenu[c] == b["attendu"][c]:
                justes[c] += 1
            else:
                erreurs.append(f"{b['id']} {c} : attendu {b['attendu'][c]}, obtenu {obtenu[c]}")
    scores = {c: round(justes[c] / comptes[c], 3) for c in CRITERES}
    echecs = [c for c in CRITERES if scores[c] < seuils[c]]
    return {"moteur": nom, "n": len(briefs), "scores": scores, "seuils": seuils, "echecs": echecs, "erreurs": erreurs,
            "jetons_par_demande": round((jetons_e + jetons_s) / len(briefs), 1)}


if __name__ == "__main__":
    rapport = evaluer(moteur_depuis_env())
    print(f"Moteur : {rapport['moteur']} · {rapport['n']} demandes · {rapport['jetons_par_demande']} jetons par demande")
    for c, s in rapport["scores"].items():
        print(f"  {c:<24} {s:.0%}  (seuil {rapport['seuils'][c]:.0%}){'  ÉCHEC' if c in rapport['echecs'] else ''}")
    for e in rapport["erreurs"][:30]:
        print("   -", e)
    if "--bloquant" in sys.argv and rapport["echecs"] and rapport["moteur"] != "regles":
        sys.exit(1)
