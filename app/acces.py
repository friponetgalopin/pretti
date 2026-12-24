"""Verrou par code d'accès : un seul code partagé, demandé pour tout le site (STACK.md §8)."""

import hashlib
import hmac
import sqlite3

from fastapi import Request

from app import db

COOKIE = "acces"
MAX_TRIES = 5
BLOCK_MINUTES = 15
OPEN = {"/code", "/healthz", "/healthz/lb", "/robots.txt", "/manifest.webmanifest", "/sw.js"}


def cookie_value(conn: sqlite3.Connection) -> str:
    """Dépend du code : en changer déconnecte tout le monde."""
    key, code = db.setting(conn, "secret_key"), db.setting(conn, "access_code")
    return hmac.new(key.encode(), code.encode(), hashlib.sha256).hexdigest()


def allowed(request: Request) -> bool:
    path = request.url.path
    if path in OPEN or path.startswith("/static/"):
        return True
    given = request.cookies.get(COOKIE, "")
    if not given:
        return False
    conn = db.connect()
    try:
        return hmac.compare_digest(given.encode(), cookie_value(conn).encode())
    finally:
        conn.close()


def minutes_blocked(conn: sqlite3.Connection, ip: str) -> int:
    """Minutes à attendre après 5 essais ratés, 0 si l'IP peut essayer."""
    conn.execute("DELETE FROM attempt WHERE at <= datetime('now', ?)", (f"-{BLOCK_MINUTES} minutes",))
    row = conn.execute(
        "SELECT count(*) AS n, (julianday(min(at)) - julianday('now')) * 1440 + ? AS wait FROM attempt WHERE ip = ?",
        (BLOCK_MINUTES, ip),
    ).fetchone()
    return max(1, round(row["wait"])) if row["n"] >= MAX_TRIES else 0


def check_code(conn: sqlite3.Connection, ip: str, code: str) -> bool:
    given = "".join(code.split()).upper()
    if hmac.compare_digest(given.encode(), db.setting(conn, "access_code").encode()):
        conn.execute("DELETE FROM attempt WHERE ip = ?", (ip,))
        return True
    conn.execute("INSERT INTO attempt(ip) VALUES (?)", (ip,))
    return False
