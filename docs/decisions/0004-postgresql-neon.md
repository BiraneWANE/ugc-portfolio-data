# 0004. PostgreSQL sur Neon, en Europe

Date : 13 décembre 2026. Statut : acceptée.

## Besoin
Stocker briefs, devis, vidéos, droits d'usage et événements, avec des données hébergées dans l'Union européenne (RGPD).

## Décision
PostgreSQL managé chez Neon, région Francfort. Quatre schémas : raw (données brutes), app (application), events (événements du site), marts (tables prêtes pour le tableau de bord). DuckDB en local pour l'analyse.

## Options écartées
- **SQLite** : simple, mais mal adapté à un service hébergé avec sauvegardes et accès concurrents.
- **Firebase ou bases NoSQL** : moins adaptées aux relations entre briefs, devis et droits d'usage.
- **Entrepôt de données dédié** : inutile à ce volume.

## Conséquences
Sauvegarde quotidienne avec test de restauration, purge automatique des données personnelles selon la durée prévue au registre.
