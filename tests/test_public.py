"""Ce qui est commun à tout le site : en-têtes, erreurs, santé, PWA."""

from concurrent.futures import ThreadPoolExecutor

from app import config


def test_entetes_de_securite(client):
    h = client.get("/code").headers
    assert "default-src 'self'" in h["content-security-policy"]
    assert "unsafe-inline" not in h["content-security-policy"]
    assert h["x-content-type-options"] == "nosniff"


def test_statique_versionne_immuable(client):
    r = client.get("/static/css/app.css?v=x")
    assert r.status_code == 200 and "immutable" in r.headers["cache-control"]


def test_introuvable(client):
    r = client.get("/nulle-part")
    assert r.status_code == 404 and "existe pas ou plus" in r.text and "Not Found" not in r.text


def test_introuvable_htmx(client):
    r = client.get("/nulle-part", headers={"HX-Request": "true"})
    assert r.status_code == 404 and "<html" not in r.text


def test_sante(client, data_dir):
    assert client.get("/healthz").json() == {"ok": True}
    assert client.get("/healthz/lb").status_code == 200
    (data_dir / f"drain-{config.PORT}").touch()
    assert client.get("/healthz/lb").status_code == 503
    assert client.get("/healthz").status_code == 200


def test_robots(client, monkeypatch):
    assert "Allow: /" in client.get("/robots.txt").text
    monkeypatch.setattr(config, "PUBLIC", False)
    assert "Disallow: /" in client.get("/robots.txt").text
    assert client.get("/code").headers["x-robots-tag"].startswith("noindex")


def test_pwa(client):
    m = client.get("/manifest.webmanifest")
    assert m.status_code == 200 and m.json()["name"] == config.TITLE
    sw = client.get("/sw.js")
    assert sw.status_code == 200 and sw.headers["cache-control"] == "no-cache"


def test_envoi_trop_lourd(client):
    r = client.post("/objets", content=b"x", headers={"content-length": str(16 * 1024 * 1024)})
    assert r.status_code == 413 and "15 Mo" in r.text


def test_adresse_abimee(logged):
    assert logged("Léa").get("/objets/abc").status_code == 404


def test_requetes_simultanees(logged, add_item):
    """FastAPI répartit une requête sur plusieurs threads : la connexion SQLite doit le supporter."""
    add_item("Karim", "Perceuse")
    c = logged("Léa")
    with ThreadPoolExecutor(8) as pool:
        assert {r.status_code for r in pool.map(lambda _: c.get("/"), range(40))} == {200}
