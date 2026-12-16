"""Devis PDF généré depuis une demande, avec la même grille de prix que le site."""
from __future__ import annotations

import io
from dataclasses import dataclass, field
from datetime import date, timedelta

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from .config import lire_reglage
from .quote import Quote

BRUN = HexColor("#3B2A20")
TERRACOTTA = HexColor("#A44A28")
BEIGE = HexColor("#F4EDE4")
GRIS = HexColor("#6B5A4E")
VALIDITE_JOURS = 30


@dataclass(frozen=True)
class Emettrice:
    """Coordonnées légales, lues dans l'environnement : rien de personnel dans le dépôt."""
    nom: str = field(default_factory=lambda: lire_reglage("DEVIS_NOM", "[Nom de la créatrice]"))
    siren: str = field(default_factory=lambda: lire_reglage("DEVIS_SIREN", "[SIREN]"))
    adresse: str = field(default_factory=lambda: lire_reglage("DEVIS_ADRESSE", "[Adresse]"))
    email: str = field(default_factory=lambda: lire_reglage("DEVIS_EMAIL", "[Adresse mail]"))


def numero_devis(annee: int, rang: int) -> str:
    return f"D-{annee}-{rang:03d}"


def euro(montant: int) -> str:
    return f"{montant:,}".replace(",", " ") + " €"


def build_pdf(emettrice: Emettrice, numero: str, jour: date, client: dict, quote: Quote, droits: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4, pageCompression=1)
    c.setTitle(f"Devis {numero}")
    c.setAuthor(emettrice.nom)
    largeur, hauteur = A4
    marge = 20 * mm
    y = hauteur - marge

    c.setFillColor(BEIGE)
    c.rect(0, hauteur - 48 * mm, largeur, 48 * mm, stroke=0, fill=1)
    c.setFillColor(BRUN)
    c.setFont("Helvetica-Bold", 22)
    c.drawString(marge, y - 8 * mm, "Devis")
    c.setFont("Helvetica", 10)
    c.drawRightString(largeur - marge, y - 4 * mm, f"N° {numero}")
    c.drawRightString(largeur - marge, y - 9 * mm, f"Date : {jour.strftime('%d/%m/%Y')}")
    c.drawRightString(largeur - marge, y - 14 * mm,
                      f"Valable jusqu'au {(jour + timedelta(days=VALIDITE_JOURS)).strftime('%d/%m/%Y')}")

    y = hauteur - 60 * mm
    c.setFont("Helvetica-Bold", 10)
    c.drawString(marge, y, emettrice.nom)
    c.drawString(largeur / 2, y, client["marque"])
    c.setFont("Helvetica", 9)
    c.setFillColor(GRIS)
    for i, ligne in enumerate([f"SIREN {emettrice.siren}", emettrice.adresse, emettrice.email]):
        c.drawString(marge, y - (i + 1) * 5 * mm, ligne)
    for i, ligne in enumerate([client["contact"], client["email"]]):
        c.drawString(largeur / 2, y - (i + 1) * 5 * mm, ligne)

    y -= 32 * mm
    c.setFillColor(BRUN)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(marge, y, "Désignation")
    c.drawRightString(largeur - marge, y, "Montant")
    c.setStrokeColor(BRUN)
    c.line(marge, y - 3 * mm, largeur - marge, y - 3 * mm)
    c.setFont("Helvetica", 10)
    y -= 10 * mm
    for line in quote.lines:
        c.drawString(marge, y, line.label)
        c.drawRightString(largeur - marge, y, euro(line.amount))
        y -= 7 * mm
    for note in quote.on_quote:
        c.setFillColor(GRIS)
        c.drawString(marge, y, f"Sur devis : {note}")
        c.drawRightString(largeur - marge, y, "à définir")
        c.setFillColor(BRUN)
        y -= 7 * mm

    c.line(marge, y + 2 * mm, largeur - marge, y + 2 * mm)
    y -= 6 * mm
    c.setFont("Helvetica-Bold", 13)
    c.setFillColor(TERRACOTTA)
    c.drawString(marge, y, "Total")
    c.drawRightString(largeur - marge, y, euro(quote.total) + (" + sur devis" if quote.on_quote else ""))

    y -= 16 * mm
    c.setFillColor(GRIS)
    c.setFont("Helvetica", 9)
    for texte in [
        "TVA non applicable, article 293 B du CGI.",
        f"Droits d'utilisation : {droits}",
        "Conditions : 50 % à la commande, 50 % à la livraison, par virement, sous 15 jours après facture.",
        "Le détail (brief, retouches, droits, présence d'enfants) est précisé dans le contrat signé avant le tournage.",
        "Bon pour accord, date et signature :",
    ]:
        c.drawString(marge, y, texte)
        y -= 6 * mm

    c.showPage()
    c.save()
    return buf.getvalue()


def droits_pour(pricing: dict, fmt: str) -> str:
    chosen = next(f for f in pricing["formats"] if f["id"] == fmt)
    if chosen.get("ads"):
        return "réseaux sociaux de la marque et publicité payante, 12 mois à compter de la livraison."
    if fmt == "sans-montage":
        return "réseaux sociaux de la marque, 12 mois à compter de la livraison."
    return "réseaux sociaux organiques de la marque (sans publicité payante)."
