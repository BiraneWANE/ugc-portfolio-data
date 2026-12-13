# 0003. Un seul service FastAPI dans Docker sur Render

Date : 13 décembre 2026. Statut : acceptée.

## Besoin
Un back-office pour la créatrice, la réception des briefs et la collecte d'événements, maintenable par une seule personne.

## Décision
Un seul service FastAPI, empaqueté avec Docker, hébergé sur Render en région européenne. Docker garantit le même comportement en local, en CI et en production.

## Options écartées
- **Plusieurs microservices** : complexité sans bénéfice à ce volume.
- **Un CMS sans tête payant** : coût mensuel et dépendance pour peu de fonctions utiles.
- **Kubernetes** : surdimensionné pour un service (voir fiche 0007).

## Conséquences
Le mainteneur connaît déjà FastAPI et Render, ce qui réduit le risque. Coût d'environ 7 € par mois.
