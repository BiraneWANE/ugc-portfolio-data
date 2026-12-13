# 0005. GitHub Actions plutôt qu'Airflow

Date : 13 décembre 2026. Statut : acceptée.

## Besoin
Lancer automatiquement les tests, les sauvegardes, le traitement des vidéos et les déploiements.

## Décision
Quatre workflows GitHub Actions : ci (tests et évaluation de l'IA), nightly (sauvegardes, purge, alertes), video (traitement des nouvelles vidéos), deploy (mise en ligne).

## Options écartées
- **Airflow, Dagster, Prefect** : utiles pour des dizaines de tâches dépendantes. Ici, quatre tâches simples : un orchestrateur coûterait un serveur et de la maintenance pour rien.
- **Tâches planifiées sur le serveur** : moins visibles, sans historique ni alerte intégrés.

## Conséquences
Tout est versionné avec le code et visible dans l'historique GitHub.
