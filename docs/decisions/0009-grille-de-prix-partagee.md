# 0009. Une seule grille de prix pour le site et le service

Date : 14 décembre 2026. Statut : acceptée.

## Besoin
Le site affiche un prix au visiteur ; le service enregistre la demande avec un prix. Les deux doivent toujours être identiques, et un visiteur ne doit pas pouvoir imposer son propre prix.

## Décision
- La grille de prix est un seul fichier de données : `apps/site/src/data/pricing.json`, lu par le site et copié dans l'image Docker du service.
- Le calcul existe en JavaScript (site) et en Python (service). Le service recalcule toujours le prix et ignore tout montant envoyé.
- Les deux calculs sont vérifiés en CI sur les mêmes cas de référence : `data/contrats/devis-cas.json`. Si l'un des deux change seul, la CI échoue.
- Chaque demande garde l'empreinte de la grille utilisée (`grille_version`), pour savoir à quel tarif elle a été estimée.

## Options écartées
- **Calcul uniquement côté serveur** : le calculateur demanderait un appel réseau à chaque clic.
- **Calcul uniquement côté navigateur** : le prix enregistré pourrait être falsifié.
