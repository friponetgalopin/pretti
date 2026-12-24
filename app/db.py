"""SQLite sans ORM : une connexion par requête, requêtes paramétrées, migrations additives."""

import secrets
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from app import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- Essais ratés du code d'accès (acces.py) : effacés après 15 minutes.
CREATE TABLE IF NOT EXISTS attempt (
    ip TEXT NOT NULL,
    at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Un voisin. address = rue et ville, sans numéro ; lat/lon arrondis à ~100 m, NULL si la rue n'a pas été localisée.
CREATE TABLE IF NOT EXISTS user (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    address    TEXT NOT NULL,
    lat        REAL,
    lon        REAL,
    contact    TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS item (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    photo       TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS item_user ON item(user_id);

CREATE TABLE IF NOT EXISTS item_tag (
    item_id INTEGER NOT NULL REFERENCES item(id) ON DELETE CASCADE,
    tag     TEXT NOT NULL,
    PRIMARY KEY (item_id, tag)
);
CREATE INDEX IF NOT EXISTS item_tag_tag ON item_tag(tag);

-- Une demande d'emprunt. status : demande → accepte → rendu, ou demande → refuse | annule.
CREATE TABLE IF NOT EXISTS loan (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id    INTEGER NOT NULL REFERENCES item(id) ON DELETE CASCADE,
    user_id    INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    message    TEXT NOT NULL DEFAULT '',
    status     TEXT NOT NULL DEFAULT 'demande',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS loan_user ON loan(user_id);
CREATE INDEX IF NOT EXISTS loan_item ON loan(item_id);
-- Garanti par la base, car deux instances de l'application tournent : un objet n'est prêté qu'une fois à la fois,
-- et une personne n'a qu'une demande en attente par objet.
CREATE UNIQUE INDEX IF NOT EXISTS loan_un_seul_pret ON loan(item_id) WHERE status = 'accepte';
CREATE UNIQUE INDEX IF NOT EXISTS loan_une_demande ON loan(item_id, user_id) WHERE status = 'demande';

CREATE VIRTUAL TABLE IF NOT EXISTS item_fts USING fts5(
    name, description, content='item', content_rowid='id', tokenize='unicode61 remove_diacritics 2'
);
CREATE TRIGGER IF NOT EXISTS item_ai AFTER INSERT ON item BEGIN
    INSERT INTO item_fts(rowid, name, description) VALUES (new.id, new.name, new.description);
END;
CREATE TRIGGER IF NOT EXISTS item_ad AFTER DELETE ON item BEGIN
    INSERT INTO item_fts(item_fts, rowid, name, description) VALUES ('delete', old.id, old.name, old.description);
END;
CREATE TRIGGER IF NOT EXISTS item_au AFTER UPDATE ON item BEGIN
    INSERT INTO item_fts(item_fts, rowid, name, description) VALUES ('delete', old.id, old.name, old.description);
    INSERT INTO item_fts(rowid, name, description) VALUES (new.id, new.name, new.description);
END;
"""

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sans 0/O ni 1/I, trop proches à lire


def new_access_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))


def connect() -> sqlite3.Connection:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    # isolation_level=None : transactions explicites. check_same_thread=False : FastAPI ouvre, utilise et ferme la
    # connexion d'une requête dans des threads différents, mais l'un après l'autre.
    conn = sqlite3.connect(config.DB_PATH, timeout=10, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


def get_db() -> Iterator[sqlite3.Connection]:
    """Dépendance FastAPI : conn=Depends(db.get_db)."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Plusieurs écritures liées : with db.transaction(conn): ..."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}


def _migrate(conn: sqlite3.Connection) -> None:
    """Évolutions du schéma : uniquement ajouter (colonne absente, ligne absente). Jamais DROP ni RENAME.

    Exemple :
        if "photo" not in columns(conn, "item"):
            conn.execute("ALTER TABLE item ADD COLUMN photo TEXT")
    Chaque migration a son test dans tests/test_migration.py.
    """
    for key, value in (("access_code", new_access_code()), ("secret_key", secrets.token_hex(32))):
        conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)", (key, value))


def init() -> None:
    """Crée ou met à jour la base. Idempotent : lancé à chaque déploiement."""
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        _migrate(conn)
    finally:
        conn.close()


def setting(conn: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
