# ugc-portfolio-data

Portfolio vidéo et outil de gestion pour une créatrice UGC (User Generated Content), conçu comme un produit data réutilisable pour d'autres créatrices.

> Projet en construction (décembre 2026). La cliente est anonyme : toutes les données de ce dépôt sont factices.

## Le problème

Une créatrice UGC vend des vidéos courtes aux marques. Elle a besoin de trois choses que les portfolios existants (pages Canva, mini-sites) ne donnent pas ensemble :

1. **Montrer ses vidéos** pour qu'elles se lancent vite sur téléphone, là où les marques les regardent.
2. **Recevoir des demandes exploitables** : un brief structuré et un devis calculé, plutôt que des messages vagues.
3. **Piloter son activité** : demandes, devis, droits d'usage qui expirent, coûts.

## Ce que fait le produit

| Brique | Rôle |
| --- | --- |
| Site portfolio | Galerie vidéo filtrable, méthode, tarifs publics, FAQ |
| Configurateur de devis | La marque choisit ses options, voit le prix, envoie un brief prérempli |
| Espace de la créatrice | Ajout de vidéos, textes et prix modifiables, liste des demandes, devis PDF |
| Pipeline vidéo | Encodage, sous-titres et fiche de chaque vidéo, sans traitement en double |
| Tri des demandes par IA | Résumé et qualification de chaque brief, avec jeu d'évaluation bloquant en CI |
| Suivi des droits d'usage | Alerte 30 jours avant la fin d'un droit publicitaire |
| Gouvernance | RGPD, purge automatique, sauvegardes testées, coût par cliente |
| Sécurité | Double authentification, protection des formulaires, secrets hors du code |

## Architecture

| Couche | Outil | Pourquoi |
| --- | --- | --- |
| Site | Astro sur Cloudflare Pages | Pages générées à l'avance : affichage rapide sur mobile, hébergement gratuit |
| Vidéo | Bunny Stream | Lecture adaptative au réseau, meilleur rapport qualité-prix (test contre Mux prévu) |
| Service | FastAPI dans Docker, sur Render (UE) | Un seul service pour l'espace créatrice, les briefs et les événements |
| Données | PostgreSQL (Neon, Francfort) | Base de référence, données hébergées en Europe |
| Automatisation | GitHub Actions | Tests, sauvegardes, traitement vidéo et déploiement au même endroit que le code |

Chaque choix est expliqué dans [docs/decisions](docs/decisions/), avec les options écartées. Coût visé : moins de 20 € par mois par cliente.

## Organisation du dépôt

```
apps/site        site portfolio (Astro)
apps/api         service FastAPI : espace créatrice, briefs, événements
pipelines/video  traitement des vidéos
data             modèles de données et transformations
infra            configuration par cliente
tests            tests de bout en bout
docs/decisions   fiches de décision
```

## Principes

- Chaque outil doit servir la cliente, la maintenance ou la revente. Rien pour la démonstration seule.
- Aucune donnée personnelle dans le dépôt. Les secrets restent dans GitHub Secrets et Render.
- Une installation par cliente, à partir d'un fichier de configuration.
