"""Gabarits Jinja, assets versionnés, filtres d'affichage."""

import hashlib
from datetime import date, datetime
from functools import cache
from pathlib import Path
from urllib.parse import quote

from fastapi import Request, Response
from fastapi.templating import Jinja2Templates

from app import config, geo

APP = Path(__file__).resolve().parent
STATIC = APP / "static"
templates = Jinja2Templates(directory=APP / "templates")

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


@cache
def _version(path: str) -> str:
    return hashlib.md5((STATIC / path).read_bytes()).hexdigest()[:10]


def static(path: str) -> str:
    """URL d'un fichier statique avec empreinte : servi avec Cache-Control immutable (1 an)."""
    return f"/static/{path}?v={_version(path)}"


def date_fr(value: date | datetime | str) -> str:
    """« Aujourd'hui », « Hier », « Demain », sinon « Lundi 24 nov. »."""
    d = date.fromisoformat(value[:10]) if isinstance(value, str) else value
    d = d.date() if isinstance(d, datetime) else d
    delta = (d - datetime.now(config.TZ).date()).days
    if delta in (-1, 0, 1):
        return {-1: "Hier", 0: "Aujourd'hui", 1: "Demain"}[delta]
    return f"{JOURS[d.weekday()].capitalize()} {d.day} {MOIS[d.month - 1]}"


def contact_href(contact: str) -> str:
    """Lien à toucher pour écrire ou appeler : le contact est un e-mail ou un numéro (vérifié à la saisie)."""
    return f"mailto:{contact}" if "@" in contact else "tel:" + "".join(c for c in contact if c in "+0123456789")


templates.env.globals.update(static=static, config=config)
templates.env.filters.update(date_fr=date_fr, contact_href=contact_href, distance_fr=geo.distance_fr)


def is_htmx(request: Request) -> bool:
    return request.headers.get("HX-Request") == "true"


def render(request: Request, name: str, status_code: int = 200, **ctx):
    ctx.setdefault("user", getattr(request.state, "user", None))  # posé par auth.require_user, lu par base.html
    return templates.TemplateResponse(request, name, ctx, status_code=status_code)


def flash(response: Response, message: str) -> Response:
    """Message à montrer sur la page suivante, après une redirection : app.js le lit, l'affiche et l'efface."""
    response.set_cookie("flash", quote(message), max_age=30, samesite="lax", secure=config.SECURE)
    return response


def safe_next(path: str) -> str:
    """Seulement un chemin de ce site : « //exemple.fr » ou « /\\exemple.fr » mènerait ailleurs."""
    return path if path.startswith("/") and not path.startswith(("//", "/\\")) else "/"
