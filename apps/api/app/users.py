"""Création d'un compte pour l'espace d'administration.

    python -m app.users ajouter adresse@mail.fr creatrice
    python -m app.users reinitialiser adresse@mail.fr

« ajouter » crée un compte. « reinitialiser » donne à un compte existant un nouveau mot de passe et une
nouvelle clé (téléphone perdu, clé vue par quelqu'un d'autre) et ferme toutes ses sessions ouvertes.
Le mot de passe est demandé sans s'afficher. Le programme donne ensuite une clé à saisir
dans une application d'authentification (Google Authenticator, 1Password…), qui fournira
le code à 6 chiffres demandé à chaque connexion.
"""
from __future__ import annotations

import getpass
import sys

from sqlalchemy import delete, select

from .auth import hash_password, new_totp_secret, totp_uri
from .config import get_settings
from .db import Session_, Utilisateur, init_db, make_engine, session_factory

MIN_LENGTH = 12


def ajouter(email: str, role: str, password: str) -> str:
    if role not in ("creatrice", "mainteneur"):
        raise SystemExit("Rôle attendu : creatrice ou mainteneur.")
    if len(password) < MIN_LENGTH:
        raise SystemExit(f"Mot de passe trop court : {MIN_LENGTH} caractères au minimum.")
    engine = make_engine(get_settings().database_url)
    init_db(engine)
    secret = new_totp_secret()
    with session_factory(engine)() as db:
        if db.scalar(select(Utilisateur).where(Utilisateur.email == email.lower())):
            raise SystemExit("Ce compte existe déjà.")
        db.add(Utilisateur(email=email.lower(), role=role, mot_de_passe=hash_password(password), totp_secret=secret))
        db.commit()
    return secret


def reinitialiser(email: str, password: str) -> str:
    """Nouveau mot de passe et nouvelle clé pour un compte existant ; ferme toutes ses sessions."""
    if len(password) < MIN_LENGTH:
        raise SystemExit(f"Mot de passe trop court : {MIN_LENGTH} caractères au minimum.")
    engine = make_engine(get_settings().database_url)
    init_db(engine)
    secret = new_totp_secret()
    with session_factory(engine)() as db:
        compte = db.scalar(select(Utilisateur).where(Utilisateur.email == email.lower()))
        if compte is None:
            raise SystemExit("Aucun compte avec cette adresse.")
        compte.mot_de_passe = hash_password(password)
        compte.totp_secret = secret
        db.execute(delete(Session_).where(Session_.utilisateur_id == compte.id))
        db.commit()
    return secret


def _demander_mot_de_passe() -> str:
    pw = getpass.getpass("Mot de passe (12 caractères minimum) : ")
    if pw != getpass.getpass("Confirmez : "):
        raise SystemExit("Les deux mots de passe sont différents.")
    return pw


if __name__ == "__main__":
    usage = ("Usage : python -m app.users ajouter adresse@mail.fr creatrice|mainteneur\n"
             "        python -m app.users reinitialiser adresse@mail.fr")
    if len(sys.argv) == 4 and sys.argv[1] == "ajouter":
        email = sys.argv[2]
        secret = ajouter(email, sys.argv[3], _demander_mot_de_passe())
    elif len(sys.argv) == 3 and sys.argv[1] == "reinitialiser":
        email = sys.argv[2]
        secret = reinitialiser(email, _demander_mot_de_passe())
        print("\nAncienne clé et anciennes sessions supprimées.")
    else:
        raise SystemExit(usage)
    print("\nCompte prêt. Dans l'application d'authentification, ajoutez un compte avec cette clé :")
    print(f"  {secret}")
    print("Ou ouvrez ce lien sur le téléphone :")
    print(f"  {totp_uri(secret, email)}")
    print("Ne gardez pas cette clé ailleurs que dans l'application.")
