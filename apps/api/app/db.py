"""Base de données : PostgreSQL (Neon) en production, SQLite en local et dans les tests."""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, Integer, String, Text, create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

# Schémas PostgreSQL : raw (données brutes), app (application), events (mesure d'audience), marts (tableaux de bord).
SCHEMAS = ("raw", "app", "events", "marts")
STATUSES = ("nouvelle", "en_cours", "acceptee", "refusee", "sans_suite")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Demande(Base):
    """Une demande envoyée par une marque depuis le site. Seules les données utiles sont gardées."""

    __tablename__ = "demandes"
    __table_args__ = {"schema": "app"}

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    marque: Mapped[str] = mapped_column(String(120))
    contact: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254))
    site_marque: Mapped[str | None] = mapped_column(String(300), nullable=True)
    format: Mapped[str] = mapped_column(String(40))
    quantite: Mapped[int] = mapped_column(Integer)
    options: Mapped[list] = mapped_column(JSON, default=list)
    sur_devis: Mapped[list] = mapped_column(JSON, default=list)
    total_eur: Mapped[int] = mapped_column(Integer)
    grille_version: Mapped[str] = mapped_column(String(64))
    message: Mapped[str] = mapped_column(Text)
    statut: Mapped[str] = mapped_column(String(20), default="nouvelle", index=True)
    consentement_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    devis_numero: Mapped[str | None] = mapped_column(String(20), nullable=True, unique=True)
    # Proposition de tri (l'IA propose, la créatrice décide), avec sa traçabilité.
    tri: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    tri_moteur: Mapped[str | None] = mapped_column(String(80), nullable=True)
    tri_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    tri_jetons: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Suivi des droits d'utilisation après livraison.
    livree_le: Mapped[date | None] = mapped_column(Date, nullable=True)
    droits_fin: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    alerte_droits_envoyee: Mapped[bool] = mapped_column(Boolean, default=False)


class Utilisateur(Base):
    """Personne autorisée dans l'espace d'administration (la créatrice, le mainteneur)."""

    __tablename__ = "utilisateurs"
    __table_args__ = {"schema": "app"}

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    role: Mapped[str] = mapped_column(String(20), default="creatrice")  # creatrice ou mainteneur
    mot_de_passe: Mapped[str] = mapped_column(String(200))
    totp_secret: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    derniere_connexion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Session_(Base):
    __tablename__ = "sessions"
    __table_args__ = {"schema": "app"}

    jeton_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    utilisateur_id: Mapped[str] = mapped_column(String(36), index=True)
    expire_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Video(Base):
    """Vidéo du portfolio. Le fichier est chez Bunny Stream ; ici, seulement sa fiche."""

    __tablename__ = "videos"
    __table_args__ = {"schema": "app"}

    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # identifiant Bunny
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    titre: Mapped[str] = mapped_column(String(120))
    marque: Mapped[str] = mapped_column(String(120), default="")
    theme: Mapped[str] = mapped_column(String(40))
    contexte: Mapped[str] = mapped_column(String(200), default="")
    ordre: Mapped[int] = mapped_column(Integer, default=100)
    publiee: Mapped[bool] = mapped_column(Boolean, default=False)
    enfant_visible: Mapped[bool] = mapped_column(Boolean, default=False)
    accord_parents: Mapped[bool] = mapped_column(Boolean, default=False)


def make_engine(url: str) -> Engine:
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    if url.startswith("sqlite"):
        # SQLite ne connaît pas les schémas : on les ignore en local.
        engine = create_engine(url, connect_args={"check_same_thread": False})
        return engine.execution_options(schema_translate_map={s: None for s in SCHEMAS})
    return create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2)


def init_db(engine: Engine) -> None:
    """Crée les schémas et les tables s'ils n'existent pas. Sans effet s'ils existent déjà."""
    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            for schema in SCHEMAS:
                conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))
    Base.metadata.create_all(engine)


def session_factory(engine: Engine) -> sessionmaker:
    return sessionmaker(bind=engine, expire_on_commit=False)


if __name__ == "__main__":  # python -m app.db : prépare la base indiquée par DATABASE_URL
    from .config import get_settings

    init_db(make_engine(get_settings().database_url))
    print("Base prête.")
