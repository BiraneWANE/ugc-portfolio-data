# Service des demandes (FastAPI)

Reçoit les demandes envoyées par les marques depuis le site, recalcule le devis côté serveur et les garde dans la base pour la créatrice.

## Ce qu'il fait

| Adresse | Rôle |
| --- | --- |
| `GET /sante` | Vérifie que le service et la base répondent (utilisé par Render) |
| `POST /demandes` | Reçoit une demande du formulaire public |
| `GET /admin/demandes` | Liste des demandes (accès réservé) |
| `PATCH /admin/demandes/{id}` | Change le statut : nouvelle, en_cours, acceptee, refusee, sans_suite |
| `/espace/` | Page de la créatrice : connexion, ajout et publication des vidéos, demandes reçues |
| `POST /admin/connexion` | Connexion : adresse, mot de passe et code à 6 chiffres |
| `GET, POST, PATCH, DELETE /admin/videos` | Gestion des vidéos (fiche ici, fichier chez Bunny Stream) |
| `GET /videos` | Vidéos publiées, lues par le site au moment de sa construction |
| `GET /admin/demandes/{id}/devis.pdf` | Devis PDF numéroté (D-AAAA-NNN), même grille de prix que le site |
| `POST /admin/demandes/{id}/tri` | Relance le tri par l'IA (fait automatiquement à l'arrivée de la demande) |
| `POST /admin/demandes/{id}/livraison` | Date de livraison ; calcule la fin des droits (12 mois en publicité et sans montage) |
| `GET /admin/droits` | Droits en cours et jours restants |
| `GET /admin/tableau` | Chiffres de l'activité : demandes, chiffre d'affaires accepté, panier moyen, taux d'acceptation |

## Chaque nuit
`python -m app.purge` supprime les demandes anciennes (RGPD) et prévient la créatrice par mail 30 jours avant la fin des droits d'une vidéo. Lancé par `.github/workflows/nightly.yml`.

## Mail et tri par l'IA
- À chaque demande, un mail court part vers la créatrice (n'importe quel fournisseur SMTP, réglages `SMTP_*` et `NOTIFY_*`). Sans réglage, rien n'est envoyé.
- Le tri par l'IA (fiche 0006) propose une catégorie, l'urgence, ce qui manque, et signale les enfants à l'image, les demandes hors cadre et les textes suspects. La créatrice décide toujours. Évaluation : `python -m app.evaluation`.

## Protections
- Le prix est **recalculé par le service** avec la même grille que le site (`apps/site/src/data/pricing.json`) : le montant envoyé par le navigateur n'est jamais cru. Les deux calculs sont vérifiés sur les mêmes cas (`data/contrats/devis-cas.json`).
- Tout champ inattendu est refusé ; l'adresse mail et le lien sont vérifiés ; le consentement est obligatoire.
- 5 demandes au plus par visiteur toutes les 10 minutes. L'adresse IP n'est jamais enregistrée.
- Champ piège invisible contre les robots, et vérification Cloudflare Turnstile quand la clé est configurée.
- Le site seul peut appeler le service (liste d'origines autorisées).
- En-têtes de sécurité sur chaque réponse ; aucune page de documentation publique.
- Espace de la créatrice protégé par mot de passe (haché avec scrypt) **et** code à 6 chiffres d'une application d'authentification ; 5 essais au plus par quart d'heure ; message d'erreur identique quelle que soit l'erreur.
- Session par cookie sécurisé (HttpOnly, Secure, SameSite=Strict), 12 heures ; seule l'empreinte du jeton est en base. Les modifications exigent un en-tête que seule la page de l'espace envoie.
- Les vidéos partent directement du téléphone vers Bunny Stream avec une autorisation valable une heure pour un seul fichier : la clé Bunny ne quitte jamais le serveur.
- Une vidéo où un enfant est reconnaissable ne peut pas être publiée sans l'accord écrit des deux parents coché.
- Un jeton secret (`ADMIN_TOKEN`) reste possible pour les scripts du mainteneur.
- Aucune donnée personnelle dans les journaux.
- Purge automatique des demandes refusées ou sans suite après 3 ans (`python -m app.purge`).

## Lancer en local

```
cd apps/api
python -m venv .venv
.venv\Scripts\activate          (sous Windows ; sinon : source .venv/bin/activate)
pip install -r requirements-dev.txt
pytest
uvicorn app.main:app --reload
```

Sans `DATABASE_URL`, le service utilise un fichier SQLite local. Les réglages possibles sont listés dans `.env.example` à la racine.

## Créer le compte de la créatrice

```
python -m app.users ajouter adresse@mail.fr creatrice
```

Le mot de passe est demandé sans s'afficher. Le programme donne une clé à saisir dans une application d'authentification sur le téléphone (Google Authenticator, 1Password…).

## Avec Docker

```
docker build -f apps/api/Dockerfile -t ugc-api .
docker run --rm -p 8000:8000 ugc-api
```

## Mise en ligne
`render.yaml` décrit le service pour Render. Les valeurs secrètes (adresse de la base Neon, jeton administrateur, clé Turnstile) se saisissent dans le tableau de bord Render, jamais dans le dépôt.
