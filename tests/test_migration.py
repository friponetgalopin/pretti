"""Une migration ne perd jamais de données : on part de l'ancien schéma, on lance init(), on vérifie.
Ajouter un test ici pour chaque évolution de db._migrate()."""

import sqlite3

from app import config, db


def test_init_idempotent_sans_perte(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "ancien.sqlite3")
    old = sqlite3.connect(config.DB_PATH)
    old.execute("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    old.execute("INSERT INTO settings VALUES ('code', 'ABC123')")
    old.commit()
    old.close()

    db.init()
    conn = db.connect()
    access_code = db.setting(conn, "access_code")
    db.init()

    assert db.setting(conn, "code") == "ABC123"
    assert len(access_code) == 6 and db.setting(conn, "access_code") == access_code  # créé une fois, puis gardé
    conn.close()
