# Jeu d'évaluation du tri des demandes

60 demandes **factices** (aucune vraie marque, aucune vraie personne), chacune avec le tri attendu :
catégorie, urgence, demande complète ou non, hors cadre, enfant mentionné, tentative de manipulation de l'IA.

- `briefs.jsonl` : une demande par ligne.
- `seuils.json` : score minimal par critère. La détection des tentatives de manipulation doit être parfaite.

On lance l'évaluation avec `python -m app.evaluation` depuis `apps/api`. Sans clé de modèle, c'est le tri par règles simples qui est évalué (niveau de référence) ; avec `LLM_API_KEY`, c'est le modèle.
