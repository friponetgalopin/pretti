"""Le verrou par code (STACK.md §8) : rien ne s'ouvre sans lui, et on ne le devine pas."""

import pytest

from app import cli, db


def test_sans_code_tout_est_ferme(visitor):
    for path in ("/objets/3", "/photos/x.webp", "/connexion", "/inscription"):
        r = visitor.get(path)
        assert r.status_code == 303 and r.headers["location"] == f"/code?next={path}"
    assert visitor.get("/partials/objets", headers={"HX-Request": "true"}).headers["hx-redirect"] == "/code"
    assert visitor.get("/api/x").status_code == 401
    assert visitor.post("/inscription", data={"name": "Intrus"}).headers["location"] == "/code"


def test_ce_qui_reste_ouvert(visitor):
    for path in ("/code", "/healthz", "/healthz/lb", "/robots.txt", "/manifest.webmanifest", "/sw.js"):
        assert visitor.get(path).status_code == 200
    assert visitor.get("/static/css/app.css").status_code == 200


def test_bon_code(visitor, conn):
    code = db.setting(conn, "access_code")
    r = visitor.post("/code", data={"code": f" {code[:3].lower()} {code[3:]} ", "next": "/prets"})
    assert r.status_code == 303 and r.headers["location"] == "/prets"
    assert "HttpOnly" in r.headers["set-cookie"]
    assert visitor.get("/inscription").status_code == 200


@pytest.mark.parametrize("target", ["//exemple.fr", "https://exemple.fr", "/\\exemple.fr"])
def test_next_externe_ignore(visitor, conn, target):
    r = visitor.post("/code", data={"code": db.setting(conn, "access_code"), "next": target})
    assert r.headers["location"] == "/"


def test_cinq_essais_puis_blocage(visitor, conn):
    for _ in range(5):
        r = visitor.post("/code", data={"code": "FAUX22"})
        assert r.status_code == 400 and "pas le bon code" in r.text and "FAUX22" in r.text
    good = {"code": db.setting(conn, "access_code")}
    r = visitor.post("/code", data=good)
    assert r.status_code == 429 and "15 min" in r.text
    conn.execute("UPDATE attempt SET at = datetime('now', '-16 minutes')")
    assert visitor.post("/code", data=good).status_code == 303


def test_changer_le_code_ferme_la_porte(client, conn):
    assert client.get("/inscription").status_code == 200
    db.set_setting(conn, "access_code", "NEUF22")
    assert client.get("/inscription").status_code == 303


def test_le_code_ne_sort_pas_dans_un_journal(data_dir, capsys):
    with pytest.raises(SystemExit):
        cli.show_code(renew=False)
    assert capsys.readouterr().out == ""
