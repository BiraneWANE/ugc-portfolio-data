# 0002. Vidéo sur Bunny Stream

Date : 13 décembre 2026. Statut : proposée, test contre Mux en cours.

## Besoin
Des vidéos verticales qui démarrent vite sur mobile, en bonne qualité, avec un coût qui reste faible quand le nombre de vidéos augmente.

## Décision
Bunny Stream : encodage en plusieurs qualités, lecture adaptative (HLS) dans le lecteur vidéo natif du navigateur, hls.js chargé seulement au clic, MP4 de secours. Aucune iframe tierce.

## Options écartées
- **YouTube ou Vimeo intégrés** : publicités ou marque du service, lecteur lourd, pas de contrôle du rendu.
- **Fichiers MP4 sur le site** : pas d'adaptation au réseau, démarrage lent en 4G.
- **Mux** : excellente qualité, plus cher à faible volume. Comparé à Bunny avant décision finale.

## Critères du test
Temps avant la première image sur un téléphone en 4G, qualité perçue, coût mensuel pour 30 vidéos.
