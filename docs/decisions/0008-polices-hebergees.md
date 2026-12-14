# 0008. Polices hébergées avec le site

Date : 13 décembre 2026. Statut : acceptée.

## Besoin
Les titres utilisent Fraunces et le texte DM Sans. Charger ces polices depuis les serveurs de Google transmet l'adresse IP de chaque visiteur à un tiers, ce qui pose un problème au regard du RGPD.

## Décision
Les polices sont installées avec le site (paquets @fontsource) et servies depuis le même domaine. Aucun appel à Google Fonts.

## Options écartées
- **Google Fonts en lien direct** : simple, mais transfert de données personnelles sans nécessité.
- **Polices système uniquement** : aucune question RGPD, mais l'identité visuelle choisie avec la cliente serait perdue.

## Conséquences
Quelques dizaines de kilo-octets en plus dans le site, mis en cache par le navigateur.
