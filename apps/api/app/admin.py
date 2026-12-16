"""Espace d'administration : connexion, demandes et vidéos."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import bunny
from .auth import (SESSION_COOKIE, SESSION_HOURS, new_session_token, session_expiry, token_hash,
                   verify_password, verify_totp)
from .db import Session_, Utilisateur, Video
from .security import admin_token_ok

log = logging.getLogger("ugc.admin")
router = APIRouter()
public_router = APIRouter()

THEME_PATTERN = r"^[a-z][a-z-]{0,39}$"


def get_db(request: Request):
    with request.app.state.sessions() as session:
        yield session


def bunny_cfg(request: Request) -> bunny.BunnyConfig:
    s = request.app.state.settings
    return bunny.BunnyConfig(s.bunny_api_key, s.bunny_library_id, s.bunny_cdn_hostname)


class Acteur(BaseModel):
    id: str
    email: str
    role: str


def current_user(request: Request, db: Session = Depends(get_db),
                 authorization: str | None = Header(default=None),
                 x_espace: str | None = Header(default=None)) -> Acteur:
    settings = request.app.state.settings
    # 1. Jeton du mainteneur (scripts, automatisations).
    if authorization and admin_token_ok(settings.admin_token, authorization):
        return Acteur(id="mainteneur", email="mainteneur", role="mainteneur")
    # 2. Session ouverte depuis la page /espace.
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        sess = db.get(Session_, token_hash(token))
        if sess and _aware(sess.expire_at) > datetime.now(timezone.utc):
            # Les modifications exigent un en-tête que seule notre page envoie (protection CSRF).
            if request.method not in ("GET", "HEAD") and x_espace != "1":
                raise HTTPException(status.HTTP_403_FORBIDDEN, "Requête refusée.")
            user = db.get(Utilisateur, sess.utilisateur_id)
            if user:
                return Acteur(id=user.id, email=user.email, role=user.role)
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Accès réservé.")


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


# --- Connexion -------------------------------------------------------------------------------

class ConnexionIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    email: EmailStr
    mot_de_passe: str = Field(min_length=1, max_length=200)
    code: str = Field(min_length=6, max_length=7)


@router.post("/connexion", status_code=status.HTTP_204_NO_CONTENT)
def connexion(payload: ConnexionIn, request: Request, response: Response, db: Session = Depends(get_db)) -> None:
    limiter = request.app.state.login_limiter
    ip = request.app.state.client_ip(request)
    if not (limiter.allow(ip) and limiter.allow("email:" + payload.email.lower())):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Trop d'essais. Réessayez dans 15 minutes.")
    user = db.scalar(select(Utilisateur).where(Utilisateur.email == payload.email.lower()))
    # Même message quelle que soit l'erreur : on ne révèle pas si l'adresse existe.
    if not user or not verify_password(payload.mot_de_passe, user.mot_de_passe) or not verify_totp(user.totp_secret, payload.code):
        log.warning("connexion refusée")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Identifiants ou code incorrects.")
    token, digest = new_session_token()
    db.execute(delete(Session_).where(Session_.expire_at < datetime.now(timezone.utc)))
    db.add(Session_(jeton_hash=digest, utilisateur_id=user.id, expire_at=session_expiry()))
    user.derniere_connexion = datetime.now(timezone.utc)
    db.commit()
    log.info("connexion réussie role=%s", user.role)
    response.set_cookie(SESSION_COOKIE, token, max_age=SESSION_HOURS * 3600, httponly=True,
                        secure=request.app.state.settings.secure_cookies, samesite="strict", path="/")


@router.post("/deconnexion", status_code=status.HTTP_204_NO_CONTENT)
def deconnexion(request: Request, response: Response, db: Session = Depends(get_db)) -> None:
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        db.execute(delete(Session_).where(Session_.jeton_hash == token_hash(token)))
        db.commit()
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.get("/moi", response_model=Acteur)
def moi(user: Acteur = Depends(current_user)) -> Acteur:
    return user


# --- Vidéos ----------------------------------------------------------------------------------

class VideoIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    titre: str = Field(min_length=1, max_length=120)
    marque: str = Field(default="", max_length=120)
    theme: str = Field(pattern=THEME_PATTERN)
    contexte: str = Field(default="", max_length=200)
    enfant_visible: bool = False
    accord_parents: bool = False


class VideoPatch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    titre: str | None = Field(default=None, min_length=1, max_length=120)
    marque: str | None = Field(default=None, max_length=120)
    theme: str | None = Field(default=None, pattern=THEME_PATTERN)
    contexte: str | None = Field(default=None, max_length=200)
    ordre: int | None = Field(default=None, ge=0, le=10000)
    publiee: bool | None = None
    enfant_visible: bool | None = None
    accord_parents: bool | None = None


class VideoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    titre: str
    marque: str
    theme: str
    contexte: str
    ordre: int
    publiee: bool
    enfant_visible: bool
    accord_parents: bool


def _check_publication(video: Video) -> None:
    if video.publiee and video.enfant_visible and not video.accord_parents:
        video.publiee = False
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "Un enfant est visible : cochez l'accord écrit des deux parents avant de publier.")


def _rebuild_site(request: Request) -> None:
    # La reconstruction est un bonus : une adresse mal collée ou un hébergeur indisponible
    # ne doit jamais empêcher de publier ou de retirer une vidéo.
    url = (request.app.state.settings.deploy_hook_url or "").strip().strip('"').strip("'")
    if not url:
        return
    try:
        reponse = httpx.post(url, timeout=10)
        if reponse.status_code >= 400:
            log.warning("reconstruction du site refusée (code %s)", reponse.status_code)
    except (httpx.HTTPError, httpx.InvalidURL, ValueError):
        log.warning("reconstruction du site non déclenchée : vérifiez DEPLOY_HOOK_URL")


@router.get("/videos", response_model=list[VideoOut])
def lister_videos(_: Acteur = Depends(current_user), db: Session = Depends(get_db)) -> list[Video]:
    return list(db.scalars(select(Video).order_by(Video.ordre, Video.created_at.desc())))


@router.post("/videos", status_code=status.HTTP_201_CREATED)
def creer_video(payload: VideoIn, request: Request, _: Acteur = Depends(current_user),
                db: Session = Depends(get_db)) -> dict:
    cfg = bunny_cfg(request)
    if not cfg.configured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Bunny Stream n'est pas encore configuré.")
    try:
        video_id = request.app.state.bunny_create(cfg, payload.titre)
    except httpx.HTTPError as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Bunny Stream ne répond pas.") from error
    video = Video(id=video_id, **payload.model_dump())
    db.add(video)
    db.commit()
    return {"video": VideoOut.model_validate(video).model_dump(), "envoi": bunny.upload_authorization(cfg, video_id)}


@router.patch("/videos/{video_id}", response_model=VideoOut)
def modifier_video(video_id: str, payload: VideoPatch, request: Request, _: Acteur = Depends(current_user),
                   db: Session = Depends(get_db)) -> Video:
    video = db.get(Video, video_id)
    if video is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vidéo introuvable.")
    etait_publiee = video.publiee
    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(video, key, value)
    _check_publication(video)
    db.commit()
    if video.publiee or etait_publiee:
        _rebuild_site(request)
    return video


@router.delete("/videos/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_video(video_id: str, request: Request, _: Acteur = Depends(current_user),
                    db: Session = Depends(get_db)) -> None:
    video = db.get(Video, video_id)
    if video is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vidéo introuvable.")
    cfg = bunny_cfg(request)
    if cfg.configured:
        try:
            request.app.state.bunny_delete(cfg, video_id)
        except httpx.HTTPError as erreur:
            # On garde la fiche : sinon le fichier resterait chez Bunny sans plus aucun moyen de le retrouver.
            raise HTTPException(status.HTTP_502_BAD_GATEWAY,
                                "La vidéo n'a pas pu être supprimée chez Bunny. Réessayez dans quelques minutes.") from erreur
    etait_publiee = video.publiee
    db.delete(video)
    db.commit()
    if etait_publiee:
        _rebuild_site(request)


# --- Liste publique, lue par le site au moment de sa construction ---------------------------

@public_router.get("/videos")
def videos_publiques(request: Request, response: Response, db: Session = Depends(get_db)) -> list[dict]:
    cfg = bunny_cfg(request)
    rows = db.scalars(select(Video).where(Video.publiee.is_(True)).order_by(Video.ordre, Video.created_at.desc()))
    response.headers["Cache-Control"] = "public, max-age=60"
    return [
        {"brand": v.marque, "theme": v.theme, "title": v.titre, "context": v.contexte,
         **(bunny.public_urls(cfg, v.id) if cfg.cdn_hostname else {})}
        for v in rows
    ]
