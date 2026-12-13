# 0001. Site statique Astro sur Cloudflare Pages

Date : 13 décembre 2026. Statut : acceptée.

## Besoin
Les marques regardent les portfolios sur téléphone, souvent en quelques secondes. La page doit s'afficher très vite, et la créatrice ne doit rien payer pour le trafic.

## Décision
Astro génère les pages à l'avance (site statique), Cloudflare Pages les sert depuis des serveurs proches du visiteur. Cloudflare fournit aussi HTTPS, le pare-feu et Turnstile (anti-robots sur le formulaire).

## Options écartées
- **Canva, Wix, Squarespace** : rapides à monter, mais lecteur vidéo limité, aucune donnée exploitable, pas de configurateur sur mesure.
- **Next.js** : très capable, mais plus lourd que nécessaire pour un site surtout statique.
- **WordPress** : maintenance et sécurité coûteuses pour un petit site.

## Conséquences
Le contenu dynamique (briefs, espace créatrice) passe par le service FastAPI (fiche 0003). Les pages restent servies sans serveur.
