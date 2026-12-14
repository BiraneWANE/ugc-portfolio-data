# 0011. Un produit public, une configuration privée par créatrice

Date : 14 décembre 2026. Statut : acceptée.

## Besoin
Revendre le même site à plusieurs créatrices, publier le produit sur GitHub comme vitrine technique, et ne jamais exposer les données d'une cliente (nom, prix, coordonnées), y compris dans l'historique Git.

## Décision
- Le dépôt du produit ne contient qu'une configuration fictive (`clientes/demo`).
- Chaque créatrice a un dépôt privé avec trois fichiers (`site.json`, `pricing.json`, `theme.json`) et un script de construction qui récupère le produit à une version donnée. Cloudflare Pages construit à partir de ce dépôt privé.
- Le service des demandes reçoit la configuration de la créatrice par variables d'environnement (`PRICING_JSON`, `THEMES_JSON`).
- `infra/appliquer-cliente.mjs` vérifie chaque configuration (champs obligatoires, prix entiers, couleurs valides) avant de construire.

## Options écartées
- **Une branche par créatrice dans le dépôt du produit** : les données des clientes finiraient dans l'historique public.
- **Un seul site pour toutes (multi-locataires)** : plus complexe, et une erreur exposerait les données de toutes.
- **Copier le produit pour chaque créatrice** : les corrections devraient être reportées à la main partout.

## Conséquences
Une correction du produit profite à toutes les créatrices à leur prochaine construction. Chaque créatrice peut figer une version (`PRODUCT_REF`).
