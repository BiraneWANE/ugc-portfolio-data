# Test vidéo : Bunny Stream contre Mux

Objectif : choisir le service vidéo sur des mesures, pas sur une impression (voir docs/decisions/0002).

## Vidéo de test
Une vidéo verticale de 30 secondes, tournée au téléphone (1080 × 1920), avec du mouvement et du texte à l'écran. La même vidéo est envoyée sur les deux services.

## Mesures
| Critère | Comment on mesure | Bunny | Mux |
| --- | --- | --- | --- |
| Démarrage en 4G | Temps entre le clic et la première image, sur le téléphone de Birane en 4G (3 essais, on garde la médiane) | | |
| Démarrage en Wi-Fi | Même mesure en Wi-Fi | | |
| Qualité perçue | Netteté du texte à l'écran et des visages, note de 1 à 5 | | |
| Poids de la page | Données téléchargées pour lire 10 secondes | | |
| Coût pour 30 vidéos | Encodage + stockage + 2 000 lectures par mois, d'après les grilles publiques | | |

## Règle de décision
On garde Bunny, sauf si Mux démarre nettement plus vite en 4G (plus d'une demi-seconde d'écart) pour un coût acceptable. La décision est notée dans docs/decisions/0002.
