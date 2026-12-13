# 0007. Ce qu'on ne met pas dans le projet

Date : 13 décembre 2026. Statut : acceptée.

Chaque outil doit servir la cliente, la maintenance ou la revente. Ont été écartés, parce qu'ils ajoutent du coût ou de la complexité sans besoin réel à ce volume :

- **Airflow** : quatre tâches simples suffisent (fiche 0005).
- **Kubernetes et haute disponibilité** : un seul service, quelques visites par jour.
- **Modèle prédictif de conversion** : pas assez de données pour qu'il soit fiable.
- **Base vectorielle, RAG, agents autonomes** : aucun problème qu'ils résoudraient ici.
- **Outil de tableau de bord séparé** : le tableau de bord vit dans l'espace de la créatrice.
- **Prospection automatisée** : risque d'image et de conformité pour la créatrice.

Ces options seront réévaluées si le volume ou les besoins changent.
