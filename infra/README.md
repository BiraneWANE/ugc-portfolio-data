# Installation par créatrice

Le produit (ce dépôt) est le même pour toutes. Chaque créatrice a :
- un **dépôt privé** avec sa configuration (modèle : `modele-depot-cliente/`) relié à Cloudflare Pages ;
- une **installation du service** sur Render, réglée par variables d'environnement ;
- sa **base** (projet Neon) et sa **bibliothèque vidéo** (Bunny Stream).

`appliquer-cliente.mjs` vérifie une configuration et l'applique au site avant la construction.
Voir la fiche de décision 0011.
