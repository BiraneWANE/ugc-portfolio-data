"""Service des demandes : reçoit les briefs des marques et les met à disposition de la créatrice."""
from __future__ import annotations

import hashlib
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from pathlib import Path

from fastapi.staticfiles import StaticFiles

from . import bunny, devis, notify, tri
from .taches import router as taches_router
from .suivi import router as suivi_router
from .admin import current_user, public_router, router as admin_router
from .config import Settings, get_settings, load_pricing_for, load_themes, pricing_text
from .db import Demande, init_db, make_engine, session_factory
from .quote import QuoteError, compute_quote
from .schemas import DemandeIn, DemandeOut, DemandeRecue, LigneOut, StatutIn
from .security import RateLimiter, verify_turnstile

log = logging.getLogger("ugc.api")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Cache-Control": "no-store",
}


API_CSP = "default-src 'none'; frame-ancestors 'none'"
# La page de l'espace charge ses propres fichiers et envoie les vidéos directement chez Bunny.
ESPACE_CSP = ("default-src 'self'; connect-src 'self' https://video.bunnycdn.com; img-src 'self' data: https://*.b-cdn.net; "
              "media-src 'self' blob: https://*.b-cdn.net; style-src 'self'; script-src 'self'; frame-ancestors 'none'; "
              "base-uri 'none'; form-action 'self'")
STATIC_DIR = Path(__file__).parent / "static"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    engine = make_engine(settings.database_url)
    SessionLocal = session_factory(engine)
    limiter = RateLimiter(settings.rate_limit, settings.rate_window_seconds)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        init_db(engine)
        if engine.dialect.name == "postgresql":  # en production : signaler les protections manquantes
            for manque, ok in (("TURNSTILE_SECRET_KEY", settings.turnstile_secret),
                               ("ALLOWED_ORIGINS en https", all(o.startswith("https://") for o in settings.allowed_origins)),
                               ("SECURE_COOKIES", settings.secure_cookies)):
                if not ok:
                    log.warning("réglage de sécurité manquant : %s", manque)
        yield
        engine.dispose()

    app = FastAPI(title="Service des demandes UGC", version="0.1.0", lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings = settings
    app.state.limiter = limiter
    app.state.login_limiter = RateLimiter(5, 900)
    app.state.sessions = SessionLocal
    app.state.engine = engine
    app.state.bunny_create = bunny.create_video
    app.state.bunny_delete = bunny.delete_video
    app.state.smtp = notify.SmtpConfig()
    app.state.send_mail = notify.send
    app.state.moteur_tri = tri.moteur_depuis_env()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type", "Authorization"],
        max_age=600,
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response: Response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        csp = ESPACE_CSP if request.url.path.startswith("/espace") else API_CSP
        response.headers.setdefault("Content-Security-Policy", csp)
        return response

    def get_db():
        with SessionLocal() as session:
            yield session

    def client_ip(request: Request) -> str:
        """Adresse du visiteur, sans pouvoir être falsifiée.

        Un visiteur peut écrire ce qu'il veut dans les en-têtes. On ne fait donc confiance qu'à
        l'en-tête ajouté par notre propre hébergeur : sur Render, c'est la DERNIÈRE adresse de
        X-Forwarded-For (celle que Render ajoute lui-même). Réglage : TRUSTED_PROXY_HEADER.
        """
        mode = settings.trusted_proxy_header
        if mode == "cf-connecting-ip":
            value = request.headers.get("cf-connecting-ip", "").strip()
            if value:
                return value
        elif mode == "x-forwarded-for":
            parts = [p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()]
            if parts:
                return parts[-1]
        return request.client.host if request.client else "inconnue"

    app.state.client_ip = client_ip

    def trier_demande(application: FastAPI, demande_id: str) -> None:
        """Après l'enregistrement, sans faire attendre la marque."""
        with SessionLocal() as db:
            demande = db.get(Demande, demande_id)
            if demande is None:
                return
            trace = tri.trier(demande.message, demande.format, demande.options, application.state.moteur_tri)
            demande.tri = trace.resultat.model_dump()
            demande.tri_moteur = trace.moteur
            demande.tri_version = trace.prompt_version
            demande.tri_jetons = trace.jetons_entree + trace.jetons_sortie
            db.commit()
            log.info("demande triée id=%s moteur=%s jetons=%s", demande_id, trace.moteur, demande.tri_jetons)

    def prevenir_creatrice(application: FastAPI, demande_id: str, formule: str, total: int, sur_devis: bool) -> None:
        with SessionLocal() as db:
            demande = db.get(Demande, demande_id)
            if demande is None:
                return
            themes = {t["id"]: t["label"] for t in load_themes(settings)}
            t = demande.tri or {}
            reperes = []
            if t.get("categorie"):
                reperes.append(themes.get(t["categorie"], "Autre"))
            if t.get("urgence") == "urgente":
                reperes.append("urgente")
            if t.get("enfant_mentionne"):
                reperes.append("enfant à l'image")
            if t.get("tentative_manipulation") or t.get("hors_cadre"):
                reperes.append("à vérifier avec prudence")
            message = notify.build_message(application.state.smtp, demande.marque, formule, total, sur_devis,
                                           ", ".join(reperes))
        application.state.send_mail(application.state.smtp, message)

    @app.post("/admin/demandes/{demande_id}/tri", response_model=DemandeOut, dependencies=[Depends(current_user)])
    def relancer_tri(demande_id: str, request: Request, db: Session = Depends(get_db)) -> Demande:
        if db.get(Demande, demande_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Demande introuvable.")
        trier_demande(request.app, demande_id)
        db.expire_all()
        return db.get(Demande, demande_id)

    @app.get("/admin/config", dependencies=[Depends(current_user)])
    def config_espace() -> dict:
        """Ce dont la page de l'espace a besoin : les thèmes de la créatrice."""
        return {"themes": load_themes(settings)}

    @app.get("/sante")
    def sante(db: Session = Depends(get_db)) -> dict:
        db.execute(select(1))
        return {"etat": "ok"}

    @app.post("/demandes", status_code=status.HTTP_201_CREATED, response_model=DemandeRecue)
    def creer_demande(payload: DemandeIn, request: Request, background: BackgroundTasks,
                      db: Session = Depends(get_db)) -> DemandeRecue:
        ip = client_ip(request)
        if not limiter.allow(ip):
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Trop de demandes, réessayez plus tard.")
        if payload.pseudo:
            # Robot : on répond comme si tout allait bien, sans rien enregistrer.
            log.info("demande ignorée (champ piège rempli)")
            return DemandeRecue(id="00000000-0000-0000-0000-000000000000", total_eur=0, lignes=[], sur_devis=[])
        if not verify_turnstile(settings.turnstile_secret, payload.turnstile_token, ip):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vérification anti-robot échouée.")

        pricing = load_pricing_for(settings)
        try:
            quote = compute_quote(pricing, payload.format, payload.quantite, payload.options, payload.sur_devis)
        except QuoteError as error:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error

        demande = Demande(
            marque=payload.marque,
            contact=payload.contact,
            email=str(payload.email).lower(),
            site_marque=str(payload.site_marque) if payload.site_marque else None,
            format=payload.format,
            quantite=3 if payload.quantite == pricing["packSize"] else 1,
            options=payload.options,
            sur_devis=payload.sur_devis,
            total_eur=quote.total,
            grille_version=hashlib.sha256(pricing_text(settings).encode()).hexdigest()[:12],
            message=payload.message,
            consentement_at=datetime.now(timezone.utc),
        )
        db.add(demande)
        db.commit()
        log.info("demande enregistrée id=%s total=%s", demande.id, quote.total)  # aucune donnée personnelle dans les journaux
        background.add_task(trier_demande, request.app, demande.id)
        smtp = request.app.state.smtp
        if smtp.configured:
            # Après le tri (les tâches s'enchaînent dans l'ordre) : le mail indique le thème et l'urgence proposés.
            background.add_task(prevenir_creatrice, request.app, demande.id, quote.lines[0].label, quote.total,
                                bool(quote.on_quote))
        return DemandeRecue(
            id=demande.id,
            total_eur=quote.total,
            lignes=[LigneOut(label=line.label, amount=line.amount) for line in quote.lines],
            sur_devis=quote.on_quote,
        )

    @app.get("/admin/demandes", response_model=list[DemandeOut], dependencies=[Depends(current_user)])
    def lister_demandes(request: Request, background: BackgroundTasks, statut: str | None = None,
                        db: Session = Depends(get_db)) -> list[Demande]:
        query = select(Demande).order_by(Demande.created_at.desc()).limit(200)
        if statut:
            query = query.where(Demande.statut == statut)
        demandes = list(db.scalars(query))
        # Tri par le modèle raté (service saturé, clé absente au moment de la demande) : on retente
        # quand la créatrice ouvre son espace, quelques demandes à la fois.
        if request.app.state.moteur_tri is not None:
            a_retrier = [d.id for d in demandes if tri.est_repli(d.tri_moteur) and d.statut in ("nouvelle", "en_cours")]
            for demande_id in a_retrier[:3]:
                background.add_task(trier_demande, request.app, demande_id)
        return demandes

    @app.delete("/admin/demandes/{demande_id}", status_code=status.HTTP_204_NO_CONTENT,
                dependencies=[Depends(current_user)])
    def supprimer_demande(demande_id: str, db: Session = Depends(get_db)) -> Response:
        """Demande de test, ou demande d'effacement d'une marque (RGPD).

        Sans devis : la demande est supprimée. Avec un devis : son numéro et ses montants restent
        (un numéro de devis émis ne doit jamais resservir), mais nom, contact, mail, site et message
        sont effacés.
        """
        demande = db.get(Demande, demande_id)
        if demande is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Demande introuvable.")
        if demande.devis_numero:
            demande.marque = "Demande effacée"
            demande.contact = "-"
            demande.email = "efface@invalid.invalid"
            demande.site_marque = None
            demande.message = "(contenu effacé à la demande de la marque)"
            demande.tri = None
            db.commit()
            log.info("demande anonymisée id=%s (devis %s gardé)", demande_id, demande.devis_numero)
            return Response(status_code=status.HTTP_200_OK, content='{"anonymisee": true}',
                            media_type="application/json")
        db.delete(demande)
        db.commit()
        log.info("demande supprimée id=%s", demande_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.patch("/admin/demandes/{demande_id}", response_model=DemandeOut, dependencies=[Depends(current_user)])
    def changer_statut(demande_id: str, payload: StatutIn, db: Session = Depends(get_db)) -> Demande:
        demande = db.get(Demande, demande_id)
        if demande is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Demande introuvable.")
        demande.statut = payload.statut
        db.commit()
        return demande

    @app.get("/admin/demandes/{demande_id}/devis.pdf", dependencies=[Depends(current_user)])
    def devis_pdf(demande_id: str, db: Session = Depends(get_db)) -> Response:
        demande = db.get(Demande, demande_id)
        if demande is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Demande introuvable.")
        jour = datetime.now(timezone.utc).date()
        if not demande.devis_numero:
            prefixe = f"D-{jour.year}-"
            deja = db.scalars(select(Demande.devis_numero).where(Demande.devis_numero.like(prefixe + "%"))).all()
            # Numéro suivant le plus grand déjà émis (et non le nombre de devis) : jamais deux fois le même.
            rangs = [int(n.rsplit("-", 1)[1]) for n in deja if n.rsplit("-", 1)[1].isdigit()]
            demande.devis_numero = devis.numero_devis(jour.year, max(rangs, default=0) + 1)
            db.commit()
        pricing = load_pricing_for(settings)
        quote = compute_quote(pricing, demande.format, demande.quantite, demande.options, demande.sur_devis)
        pdf = devis.build_pdf(devis.Emettrice(), demande.devis_numero, jour,
                              {"marque": demande.marque, "contact": demande.contact, "email": demande.email},
                              quote, devis.droits_pour(pricing, demande.format))
        return Response(pdf, media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="devis-{demande.devis_numero}.pdf"'})

    app.include_router(admin_router, prefix="/admin")
    app.include_router(suivi_router, prefix="/admin")
    app.include_router(public_router)
    app.include_router(taches_router)
    if STATIC_DIR.exists():
        app.mount("/espace", StaticFiles(directory=STATIC_DIR, html=True), name="espace")
    return app


app = create_app()
