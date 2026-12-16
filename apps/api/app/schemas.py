"""Formats d'échange validés : tout ce qui entre est vérifié avant d'être utilisé."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl, field_validator

from .db import STATUSES


class DemandeIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    marque: str = Field(min_length=1, max_length=120)
    contact: str = Field(min_length=1, max_length=120)
    email: EmailStr
    site_marque: HttpUrl | None = None
    format: str = Field(max_length=40)
    quantite: int = Field(ge=1, le=3)
    options: list[str] = Field(default_factory=list, max_length=10)
    sur_devis: list[str] = Field(default_factory=list, max_length=10)
    message: str = Field(min_length=10, max_length=3000)
    consentement: bool
    # Champ invisible pour les personnes : seuls les robots le remplissent.
    pseudo: str = Field(default="", max_length=200)
    turnstile_token: str | None = Field(default=None, max_length=4096)

    @field_validator("marque", "contact")
    @classmethod
    def une_seule_ligne(cls, value: str) -> str:
        # Un retour à la ligne dans le nom ferait échouer le mail d'alerte : on le remplace par un espace.
        return " ".join(value.split())

    @field_validator("consentement")
    @classmethod
    def consent_required(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Le consentement est nécessaire pour traiter la demande.")
        return value

    @field_validator("options", "sur_devis")
    @classmethod
    def unique(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(value))


class LigneOut(BaseModel):
    label: str
    amount: int


class DemandeRecue(BaseModel):
    id: str
    total_eur: int
    lignes: list[LigneOut]
    sur_devis: list[str]


class DemandeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    marque: str
    contact: str
    email: str
    site_marque: str | None
    format: str
    quantite: int
    options: list[str]
    sur_devis: list[str]
    total_eur: int
    message: str
    statut: str
    devis_numero: str | None = None
    tri: dict | None = None
    tri_moteur: str | None = None
    livree_le: date | None = None
    droits_fin: date | None = None


class StatutIn(BaseModel):
    statut: Literal[STATUSES]  # type: ignore[valid-type]
