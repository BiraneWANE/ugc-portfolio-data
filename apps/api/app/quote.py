"""Calcul des devis, identique à apps/site/src/lib/quote.js.

Le site affiche un prix ; le service le recalcule lui-même et ne fait jamais
confiance au montant envoyé par le navigateur. Les deux calculs sont vérifiés
sur les mêmes cas de référence (data/contrats/devis-cas.json).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


class QuoteError(ValueError):
    """Sélection impossible (format, option ou élément inconnu)."""


@dataclass(frozen=True)
class Line:
    label: str
    amount: int


@dataclass(frozen=True)
class Quote:
    total: int
    lines: list[Line]
    on_quote: list[str]


@lru_cache(maxsize=4)
def load_pricing(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _round_half_up(value: float) -> int:
    # Math.round en JavaScript arrondit 0,5 vers le haut ; round() en Python non.
    return int(value + 0.5)


def compute_quote(pricing: dict, fmt: str, quantity: int, options: list[str] | None = None,
                  on_quote: list[str] | None = None) -> Quote:
    formats = {f["id"]: f for f in pricing["formats"]}
    if fmt not in formats:
        raise QuoteError(f"Format inconnu : {fmt}")
    chosen = formats[fmt]
    pack_size = pricing["packSize"]
    is_pack = quantity == pack_size
    qty = pack_size if is_pack else 1

    base = _round_half_up(chosen["price"] * qty * (1 - pricing["packDiscount"])) if is_pack else chosen["price"]
    label = chosen["label"].lower()
    lines = [Line(f"Pack de {qty} vidéos {label}" if is_pack else f"1 vidéo {label}", base)]

    all_options = {o["id"]: o for o in pricing["options"]}
    for option_id in options or []:
        if option_id not in all_options:
            raise QuoteError(f"Option inconnue : {option_id}")
        option = all_options[option_id]
        amount = option["adsPrice"] if chosen.get("ads") and option.get("adsPrice") else option["price"]
        lines.append(Line(option["label"], amount))

    all_on_quote = {o["id"]: o for o in pricing["onQuote"]}
    notes = []
    for item_id in on_quote or []:
        if item_id not in all_on_quote:
            raise QuoteError(f"Élément sur devis inconnu : {item_id}")
        item = all_on_quote[item_id]
        note = item.get("note", "")
        # « Enfants à l'image : prix à discuter… » : le libellé d'abord, sinon la note seule ne veut rien dire.
        notes.append(f"{item['label']} : {note[:1].lower()}{note[1:]}" if note else item["label"])

    return Quote(total=sum(line.amount for line in lines), lines=lines, on_quote=notes)
