# Site de [nom de la créatrice]

Dépôt **privé** propre à une créatrice. Il ne contient que sa configuration ; le code vient du produit
`ugc-portfolio-data`, récupéré à chaque construction.

| Fichier | Contenu |
| --- | --- |
| `config/site.json` | Nom, textes, thèmes, exemples de vidéos, méthode, FAQ |

Dans les textes de `site.json`, `{ans depuis 2017}` affiche le nombre d'années écoulées depuis 2017 (9 en 2026, 10 en 2027) : il change tout seul chaque 1er janvier, sans reconstruire le site.

Le bloc `editrice` de `site.json` (nom, statut, SIREN, adresse) remplit la page Mentions légales, obligatoire pour un site professionnel. Sans lui, la page affiche « à compléter » : à remplir avant toute ouverture au public.

Bandeau « Ils m'ont fait confiance » : chaque marque de `brands` s'écrit `{ "nom": "Decathlon", "logo": "decathlon.svg" }`, le fichier étant posé dans `config/logos/` (nom en minuscules, sans espace, en .svg, .webp ou .png). Les logos s'affichent en gris, en couleur au survol. Pour préparer la liste sans la montrer (en attendant l'accord de la créatrice), ajouter `"afficherMarques": false` dans `site.json`. Ne mettre que des marques avec qui la créatrice a vraiment travaillé.

Ligne vers l'univers de la créatrice (facultative), sous le texte d'accroche : `"univers": { "texte": "Découvrez aussi notre quotidien sur", "liens": [{ "label": "le blog", "url": "https://..." }] }`. Avec `"style": "bouton"` (et `"couleur"` en option), le premier lien devient un petit bouton. Liens en https uniquement ; ils s'ouvrent dans un nouvel onglet pour que la marque garde le site ouvert.

Ligne « Site créé par » (facultative), tout en bas du pied de page : `"realisePar": { "texte": "Site créé par SabrinaMW", "lienTexte": "Envie d'un site comme celui-ci ?", "url": "https://..." }`. Sans `url` (ou si l'adresse n'est pas en https), seul le texte s'affiche.
| `config/pricing.json` | Grille de prix |
| `config/theme.json` | Couleurs de la charte |
| `build.sh` | Construction du site (appelée par Cloudflare Pages) |

## Mise en place (une fois)
1. Créer un dépôt privé avec ces fichiers.
2. Dans Cloudflare Pages : *Create a project* > relier ce dépôt.
   - Commande de construction : `bash build.sh`
   - Dossier de sortie : `dist`
   - Variables : `NODE_VERSION=22`, `PUBLIC_API_URL` (adresse du service sur Render), `PUBLIC_TURNSTILE_SITE_KEY`, et `PRODUCT_TOKEN` (secret) tant que le produit est privé.
3. Dans Cloudflare Pages : *Settings > Builds > Deploy hooks* : créer une adresse et la mettre dans `DEPLOY_HOOK_URL` du service Render, pour que le site se reconstruise quand la créatrice publie une vidéo.
4. Relier le nom de domaine de la créatrice dans *Custom domains*.

## Service des demandes
Une installation Render par créatrice, à partir du produit. Ses réglages propres sont des variables
d'environnement : `PRICING_JSON` (contenu de config/pricing.json), `THEMES_JSON` (les thèmes de config/site.json),
`DEVIS_*`, `NOTIFY_TO`, etc. Voir `.env.example` dans le produit.

## Vérifier avant de modifier les prix
`node produit/infra/appliquer-cliente.mjs config` vérifie la configuration et refuse un fichier incomplet.
