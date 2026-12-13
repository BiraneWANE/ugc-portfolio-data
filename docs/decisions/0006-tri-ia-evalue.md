# 0006. Tri des demandes par IA, sous contrôle

Date : 13 décembre 2026. Statut : acceptée.

## Besoin
Aider la créatrice à traiter les briefs : résumé, type de produit, budget, urgence, demande incomplète ou hors cadre.

## Décision
Un modèle de langage produit une sortie structurée validée par un schéma Pydantic. Les prompts sont versionnés. Un jeu d'évaluation de 60 briefs factices bloque la CI si la qualité baisse. Le coût en tokens est mesuré par brief. Le moteur est interchangeable. La créatrice valide toujours : l'IA propose, elle décide.

## Sécurité
Le texte d'un brief est une donnée, jamais une instruction : protection contre les demandes piégées, données personnelles réduites au minimum avant l'envoi au modèle.

## Options écartées
- **Pas d'IA** : possible, mais tri manuel plus long dès quelques demandes par semaine.
- **Agents autonomes ou base vectorielle** : aucun besoin réel ici (voir fiche 0007).
