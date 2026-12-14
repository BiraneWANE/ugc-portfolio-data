"""Suppression automatique des demandes anciennes (RGPD : on ne garde pas les données plus que nécessaire).

Supprime les demandes refusées ou sans suite dont la dernière mise à jour dépasse la durée de
conservation (3 ans par défaut, comme le recommande la CNIL pour les prospects). Les demandes
acceptées relèvent de la comptabilité et sont conservées à part.

Lancé chaque nuit par GitHub Actions : python -m app.purge
(envoie aussi les alertes de fin de droits, voir app/suivi.py)
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import delete
from sqlalchemy.engine import Engine

from .config import get_settings
from .db import Demande, init_db, make_engine


def purge(engine: Engine, retention_days: int, now: datetime | None = None) -> int:
    limit = (now or datetime.now(timezone.utc)) - timedelta(days=retention_days)
    with engine.begin() as conn:
        result = conn.execute(
            delete(Demande).where(Demande.statut.in_(("refusee", "sans_suite")), Demande.updated_at < limit)
        )
    return result.rowcount or 0


if __name__ == "__main__":
    from .notify import SmtpConfig
    from .suivi import alertes_droits

    settings = get_settings()
    engine = make_engine(settings.database_url)
    init_db(engine)
    print(f"{purge(engine, settings.retention_days)} demande(s) supprimée(s).")
    print(f"{alertes_droits(engine, SmtpConfig())} alerte(s) de fin de droits envoyée(s).")
