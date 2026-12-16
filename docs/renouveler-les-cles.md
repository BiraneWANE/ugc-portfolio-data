# Renouveler les clés d'une installation

Le site utilise quelques clés (des mots de passe entre services). Certaines expirent : il faut alors en
créer une nouvelle et la coller au bon endroit. Le service envoie un rappel par mail 30 jours, 7 jours et
la veille de l'expiration, à condition que la date soit notée dans le réglage Render `CLES_EXPIRATIONS`.

Règles : une clé ne s'écrit jamais dans un dépôt, un mail ou une conversation. On la copie sur le site du
fournisseur et on la colle directement dans Render (ou Cloudflare). Une clé par installation : si une
cliente part, on supprime sa clé sans toucher aux autres.

| Clé | Où la créer | Où la coller | Durée conseillée | Si elle expire |
|---|---|---|---|---|
| IA (tri des demandes) | platform.claude.com > *API keys* | Render : `LLM_API_KEY` | 1 an | Le tri se fait par mots-clés, moins précis ; rien ne casse. |
| Mails (Brevo, SMTP) | Brevo > *SMTP & API* > *SMTP keys* | Render : `SMTP_PASSWORD` | 1 an | Plus aucun mail d'alerte (nouvelles demandes, fin de droits, rappels). Les demandes restent dans l'espace. |
| Vidéos (Bunny Stream) | Bunny > bibliothèque > *API* | Render : `BUNNY_API_KEY` | sans expiration | L'espace ne peut plus envoyer ni supprimer de vidéo ; les vidéos en ligne restent visibles. |
| Anti-robot (Turnstile) | Cloudflare > *Turnstile* | Render : `TURNSTILE_SECRET_KEY` | sans expiration | Le formulaire refuse les demandes : à vérifier tout de suite. |
| Tâches de nuit | 48 caractères aléatoires | Render et GitHub : `TACHES_TOKEN` | sans expiration | Plus de purge ni d'alertes nocturnes. |

## Marche à suivre (exemple : clé IA)
1. Sur platform.claude.com, créer une clé nommée d'après l'installation (ex. « Site UGC – prénom de la créatrice »), durée 1 an.
2. Render > service > *Environment* > `LLM_API_KEY` > coller la nouvelle clé > *Save* (le service redémarre).
3. Dans l'espace, sur une demande, *Relancer le tri par l'IA* : le tri doit indiquer le modèle, pas « sans l'IA ».
4. Render > `CLES_EXPIRATIONS` : remplacer la date par la nouvelle (format `AAAA-MM-JJ`).
5. Supprimer l'ancienne clé chez le fournisseur.

Générer 48 caractères aléatoires (PowerShell) :
`-join ((48..57)+(65..90)+(97..122) | Get-Random -Count 48 | % {[char]$_})`
