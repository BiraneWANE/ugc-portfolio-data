# Modèle de menaces

Ce qu'on protège, contre qui, et comment. Mis à jour le 14 décembre 2026.

## Ce qu'on protège
1. Les demandes des marques (données personnelles de contacts professionnels).
2. L'espace de la créatrice (publier ou supprimer des vidéos, lire les demandes).
3. Les clés des services (Neon, Bunny, Cloudflare, mail, IA).
4. La réputation de la créatrice (site défiguré, fausses vidéos, prix modifiés).

## Menaces et parades

| Menace | Parade | Vérifié par |
| --- | --- | --- |
| Robot qui inonde le formulaire | Limite de 5 envois / 10 min par visiteur (adresse non falsifiable), champ piège, Turnstile | `test_limite_de_frequence`, `test_limite_non_contournable_par_entete`, `test_champ_piege_rien_enregistre` |
| Prix modifié dans le navigateur | Prix recalculé par le serveur, champs inconnus refusés | `test_demande_enregistree_avec_prix_recalcule` |
| Vol du mot de passe de la créatrice | Code à 6 chiffres obligatoire en plus, 5 essais / 15 min, message d'erreur identique | `test_mauvais_code_refuse`, `test_limite_essais_connexion` |
| Vol de session (cookie) | Cookie HttpOnly, Secure, SameSite=Strict, 12 h, empreinte seule en base | `test_connexion_et_session` |
| Requête forgée depuis un autre site (CSRF) | En-tête obligatoire sur les modifications + SameSite=Strict + CORS limité au site | `test_modification_sans_entete_refusee`, `test_cors_limite_au_site` |
| Injection de code dans l'espace (XSS) | Textes insérés sans interprétation (`textContent`), politique de sécurité stricte (pas de script en ligne) | Relecture, en-têtes vérifiés |
| Demande piégée qui manipule l'IA | Texte traité comme donnée, sortie validée par schéma, règles de détection en plus, l'IA ne décide rien | `test_manipulation_repérée_meme_si_le_modele_se_fait_avoir`, évaluation à 100 % |
| Fuite de la clé Bunny | Clé uniquement sur le serveur ; le navigateur reçoit une autorisation d'une heure pour un seul fichier | `test_parcours_video` |
| Clé ou mot de passe publié sur GitHub | `.env` ignoré, secrets dans Render et GitHub Secrets, analyse des secrets par GitHub | `.gitignore`, réglages du dépôt |
| Dépendance vulnérable | Dependabot chaque semaine, `npm audit` et `pip-audit` bloquants en CI | CI |
| Vidéo d'enfant publiée sans accord | Publication bloquée tant que l'accord des deux parents n'est pas coché | `test_enfant_visible_exige_accord` |
| Perte de la base | Sauvegardes Neon (restauration à un instant donné) + export de nuit, restauration testée | À mettre en place avec la mise en ligne |
| Conservation excessive (RGPD) | Purge de nuit après 3 ans pour les demandes sans suite | `test_purge` |

## Hors périmètre assumé
Attaque d'un hébergeur lui-même (Cloudflare, Render, Neon, Bunny) ; vol du téléphone déverrouillé de la créatrice (elle peut demander au mainteneur de fermer toutes les sessions).
