"""Prévient la créatrice par mail à chaque nouvelle demande.

Fonctionne avec n'importe quel fournisseur d'envoi qui propose le SMTP (Brevo, Gmail, OVH…).
Sans réglage SMTP, rien n'est envoyé : la demande reste visible dans l'espace.
Le mail ne contient que le strict nécessaire ; le détail se lit dans l'espace, après connexion.
"""
from __future__ import annotations

import logging
import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage

from .config import lire_reglage

log = logging.getLogger("ugc.notify")


@dataclass(frozen=True)
class SmtpConfig:
    host: str = field(default_factory=lambda: lire_reglage("SMTP_HOST", ""))
    port: int = field(default_factory=lambda: int(lire_reglage("SMTP_PORT", "587")))
    user: str = field(default_factory=lambda: lire_reglage("SMTP_USER", ""))
    password: str = field(default_factory=lambda: lire_reglage("SMTP_PASSWORD", ""))
    sender: str = field(default_factory=lambda: lire_reglage("NOTIFY_FROM", ""))
    recipient: str = field(default_factory=lambda: lire_reglage("NOTIFY_TO", ""))
    espace_url: str = field(default_factory=lambda: lire_reglage("ESPACE_URL", ""))

    @property
    def configured(self) -> bool:
        return bool(self.host and self.sender and self.recipient)


def build_message(cfg: SmtpConfig, marque: str, formule: str, total: int, sur_devis: bool,
                  reperes: str = "") -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = f"Nouvelle demande : {marque}"
    msg["From"] = cfg.sender
    msg["To"] = cfg.recipient
    prix = f"{total} €" + (" + éléments sur devis" if sur_devis else "")
    tri = f"\nTri proposé (à vérifier) : {reperes}" if reperes else ""
    lien = f"\n\nPour la lire et répondre : {cfg.espace_url}" if cfg.espace_url else ""
    msg.set_content(f"Bonjour,\n\nNouvelle demande de {marque}.\nFormule : {formule}\nTotal estimé : {prix}{tri}{lien}\n")
    return msg


def send(cfg: SmtpConfig, msg: EmailMessage) -> bool:
    if not cfg.configured:
        return False
    try:
        with smtplib.SMTP(cfg.host, cfg.port, timeout=10) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if cfg.user:
                smtp.login(cfg.user, cfg.password)
            smtp.send_message(msg)
        return True
    except (smtplib.SMTPException, OSError):
        log.warning("mail de notification non envoyé")
        return False
