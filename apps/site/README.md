# Site portfolio

Site Astro statique : accueil, galerie vidéo filtrable, méthode, tarifs, calculateur de devis, FAQ, mentions légales.

## Lancer le site sur son ordinateur

Il faut Node.js 22 ou plus récent.

```
cd apps/site
npm install
npm run dev
```

Le site s'ouvre sur http://localhost:4321.

## Commandes

| Commande | Rôle |
| --- | --- |
| `npm run dev` | Site en local, rechargé à chaque modification |
| `npm test` | Tests du calcul des devis |
| `npm run build` | Construit le site final dans `dist/` |

## Où modifier quoi

| Fichier | Contenu |
| --- | --- |
| `src/data/site.json` | Textes, thèmes, vidéos, chiffres, FAQ |
| `src/data/pricing.json` | Grille de prix : formules, pack, options, éléments sur devis |
| `src/lib/quote.js` | Calcul du devis, utilisé par le calculateur (et plus tard par les devis PDF) |
| `src/styles/global.css` | Couleurs et polices de la charte |

Le contenu et les prix sont des données, séparées du code : c'est ce qui permet d'installer le même site pour une autre créatrice en changeant seulement ces fichiers.
