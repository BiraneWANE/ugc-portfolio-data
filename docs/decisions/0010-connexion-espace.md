# 0010. Connexion à l'espace : mot de passe et code à 6 chiffres

Date : 14 décembre 2026. Statut : acceptée.

## Besoin
La créatrice ajoute ses vidéos et lit les demandes depuis son téléphone. Personne d'autre ne doit pouvoir le faire, même avec son mot de passe.

## Décision
- Mot de passe haché avec scrypt, plus code à usage unique (TOTP) généré par une application d'authentification.
- Implémentation avec la bibliothèque standard de Python, vérifiée sur le vecteur de test officiel de la RFC 6238 : aucune dépendance de plus à surveiller.
- Session par cookie HttpOnly, Secure, SameSite=Strict, 12 heures, empreinte seule en base.
- Limite de 5 essais par quart d'heure, par adresse IP et par compte.

## Options écartées
- **Lien magique par mail** : demande un service d'envoi de mails et rend la boîte mail point de faiblesse unique.
- **Clés d'accès (passkeys)** : le meilleur niveau, mais plus long à mettre en place ; envisagé plus tard (docs/plus-tard.md).
- **Service de connexion externe (Auth0, Clerk)** : coût et dépendance pour deux comptes.
