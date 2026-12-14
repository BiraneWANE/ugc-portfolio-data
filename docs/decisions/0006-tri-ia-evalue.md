# 0006. Tri des demandes par IA, sous contrôle

Date : 13 décembre 2026. Statut : acceptée.

## Besoin
Aider la créatrice à traiter les briefs : résumé, type de produit, budget, urgence, demande incomplète ou hors cadre.

## Décision
Un modèle de langage produit une sortie structurée validée par un schéma Pydantic. Les prompts sont versionnés. Un jeu d'évaluation de 60 briefs factices bloque la CI si la qualité baisse. Le coût en tokens est mesuré par brief. Le moteur est interchangeable. La créatrice valide toujours : l'IA propose, elle décide.

## Sécurité
Le texte d'un brief est une donnée, jamais une instruction : protection contre les demandes piégées, données personnelles réduites au minimum avant l'envoi au modèle.

## Options écartées
- **Pas d'IA** : possible, mais tri manuel plus long dès quelques demandes par semaine.
- **Agents autonomes ou base vectorielle** : aucun besoin réel ici (voir fiche 0007).

## Mise en œuvre (14 décembre 2026)
- Consigne versionnée : `apps/api/app/prompts/tri_v1.md`. La version, le moteur et le nombre de jetons sont enregistrés avec chaque tri.
- Sortie validée par le schéma `TriResultat` ; tout champ inattendu ou valeur hors liste est refusé. Deux essais, puis repli sur les règles simples : une demande n'est jamais bloquée par l'IA.
- Le modèle ne reçoit que le message, la formule et les options : ni nom, ni adresse mail, ni site.
- Jeu d'évaluation : 60 demandes factices dans `data/evaluation`, seuils dans `seuils.json` (détection des manipulations : 100 %). L'évaluation tourne en CI et bloque si le modèle passe sous un seuil.
- Niveau de référence par règles simples : 88 à 100 % selon le critère. Ces règles ont été écrites en connaissant le jeu, leur score est donc optimiste ; elles servent de repli et de filet de sécurité contre les manipulations.
- Moteur par défaut : Claude Haiku via l'API d'Anthropic (`LLM_MODEL` pour en changer) ; tout autre moteur peut être branché.
