# Mise en ligne d'une installation

Ordre à suivre. Aucune clé ne s'écrit dans le dépôt ni dans une conversation : on la copie depuis le site du service et on la colle directement dans Render ou Cloudflare.

## 1. Base de données (Neon)
1. Projet Neon de la créatrice (région Francfort) > *Connection details* > copier l'adresse `postgresql://…`.
2. La garder pour l'étape 3 (variable `DATABASE_URL`).

## 2. Vidéos (Bunny Stream)
1. Bibliothèque > *API* : copier la clé d'API et le numéro de bibliothèque.
2. Bibliothèque > *Delivery* : copier l'adresse de diffusion (`vz-….b-cdn.net`).
3. Activer le *MP4 fallback* (lecture de secours) et l'encodage premium.

## 3. Service des demandes (Render)
1. *New > Blueprint* > choisir le dépôt du produit : Render lit `render.yaml`.
2. Remplir les variables marquées comme secrètes :
   `DATABASE_URL`, `ADMIN_TOKEN` (48 caractères aléatoires), `ALLOWED_ORIGINS` (adresse du site en https),
   `BUNNY_API_KEY`, `BUNNY_LIBRARY_ID`, `BUNNY_CDN_HOSTNAME`, `NOTIFY_TO`, `DEVIS_*`, puis les réglages mail.
3. Ajouter `TRUSTED_PROXY_HEADER=x-forwarded-for`, `PRICING_JSON` et `THEMES_JSON` (contenu de la configuration de la créatrice).
4. Tri des demandes par l'IA (facultatif) : `LLM_API_KEY` (clé Anthropic dédiée à cette installation, valable 1 an).
5. Tâches de nuit : `TACHES_TOKEN` (48 caractères aléatoires), `MAINTENANCE_EMAIL` (votre adresse, pour les rappels),
   `CLES_EXPIRATIONS` (dates de fin des clés, ex. `Clé IA Anthropic=2027-12-14; Clé Brevo (mails)=2027-12-14`).
   Voir `docs/renouveler-les-cles.md`.
6. Vérifier : `https://<service>.onrender.com/sante` répond `{"etat":"ok"}`.

## 4. Compte de la créatrice
Dans le *Shell* du service Render :
```
python -m app.users ajouter adresse@mail.fr creatrice
```
La créatrice tape son mot de passe elle-même, puis ajoute la clé affichée dans son application d'authentification.

## 5. Site (Cloudflare Pages)
1. Dépôt privé de la créatrice (modèle : `infra/modele-depot-cliente`).
2. *Workers & Pages > Create > Pages > Connect to Git* > ce dépôt. Commande : `bash build.sh`, dossier : `dist`.
3. Variables : `NODE_VERSION=22`, `PUBLIC_API_URL`, `PUBLIC_TURNSTILE_SITE_KEY`, `PRODUCT_TOKEN` tant que le produit est privé.
4. *Turnstile* : créer un widget pour le domaine ; clé publique dans Pages, clé secrète dans Render (`TURNSTILE_SECRET_KEY`).
5. *Settings > Builds > Deploy hooks* : créer l'adresse, la coller dans Render (`DEPLOY_HOOK_URL`).
6. *Custom domains* : relier le domaine de la créatrice.

## 6. Tâches de nuit (GitHub)
Chaque nuit, GitHub réveille le service, qui supprime les demandes anciennes (RGPD), prévient la créatrice
30 jours avant la fin des droits d'une vidéo et vous prévient avant l'expiration d'une clé.
Dépôt du produit > *Settings > Secrets and variables > Actions* : variable `PURGE_ENABLED=true`, variable `API_URL`
(adresse du service, sans `/` à la fin) et secret `TACHES_TOKEN` (le même que dans Render).
Lancer une fois à la main (*Actions > nightly > Run workflow*) : la réponse affiche `alertes_cles`, `alertes_droits`…

## 7. Vérifications finales (sur téléphone)
- Le site s'affiche, les filtres et le calculateur marchent.
- Une demande de test arrive dans l'espace et par mail, avec le bon prix.
- La créatrice se connecte, envoie une vidéo, la publie : elle apparaît sur le site après la reconstruction (2 à 3 minutes).
- `https://securityheaders.com` donne au moins A pour le site et le service.

## 8. Avant d'annoncer le site
- Mentions légales remplies (bloc `editrice` de `site.json`) : nom, statut, SIREN, adresse professionnelle.
- Aucun texte provisoire entre crochets visible ; logos « Ils m'ont fait confiance » validés par la créatrice
  (`"afficherMarques": true` seulement après son accord, et seulement des marques avec qui elle a travaillé).
- Demandes de test supprimées dans l'espace (bouton *Supprimer*) : elles faussent les chiffres du suivi.
- Rappels créés pour les clés (réglage `CLES_EXPIRATIONS`) et date notée dans le contrat de suivi.
