# Configurations

`demo/` : une créatrice fictive (Léa Martin, Lyon) pour la démonstration publique et les tests.
Toutes les données sont inventées.

Les configurations des vraies clientes ne sont **jamais** dans ce dépôt : chacune a son dépôt privé
(modèle dans `infra/modele-depot-cliente`).

Pour essayer une configuration en local :
```
node infra/appliquer-cliente.mjs clientes/demo
cd apps/site && npm run dev
```
