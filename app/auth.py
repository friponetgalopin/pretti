"""Qui est là : prénom choisi dans une liste, derrière le verrou par code (STACK.md §8, « Interne »).

Ce n'est pas une preuve d'identité : toute personne qui a le code peut choisir n'importe quel prénom."""

import hashlib
import hmac
import sqlite3

from fastapi import Depends, Request, Response

from app import config, db

COOKIE = "session"
YEAR = 365 * 24 * 3600


class LoginRequired(Exception):
    """Aucun prénom choisi : main.py renvoie vers /connexion."""


def set_cookie(response: Response, name: str, value: str) -> None:
    response.set_cookie(name, value, max_age=YEAR, httponly=True, samesite="lax", secure=config.SECURE)


def session_value(conn: sqlite3.Connection, user_id: int) -> str:
    key = db.setting(conn, "secret_key")
    return f"{user_id}.{hmac.new(key.encode(), str(user_id).encode(), hashlib.sha256).hexdigest()}"


def require_user(request: Request, conn=Depends(db.get_db)) -> sqlite3.Row:
    """Le voisin connecté, avec le nombre de demandes qui attendent sa réponse (pastille de la navigation)."""
    given = request.cookies.get(COOKIE, "")
    user_id = given.partition(".")[0]
    if not user_id.isdecimal() or not hmac.compare_digest(given.encode(), session_value(conn, int(user_id)).encode()):
        raise LoginRequired
    user = conn.execute(
        """SELECT user.*, (SELECT count(*) FROM loan JOIN item ON item.id = loan.item_id
                           WHERE item.user_id = user.id AND loan.status = 'demande') AS pending
           FROM user WHERE id = ?""",
        (int(user_id),),
    ).fetchone()
    if user is None:
        raise LoginRequired
    request.state.user = user
    return user
