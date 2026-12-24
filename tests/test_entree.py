"""Prénom, inscription, adresse approximative, profil."""

import urllib.error

from app import geo

LEA = {"name": " Léa ", "address": "80 bis rue Paul Bellamy, Nantes", "contact": "06 12 34 56 78"}


def test_sans_prenom_on_choisit(client, people):
    r = client.get("/objets/3")
    assert r.status_code == 303 and r.headers["location"] == "/connexion?next=/objets/3"
    page = client.get("/connexion").text
    assert "Karim" in page and "k@exemple.fr" not in page


def test_choisir_son_prenom(client, people):
    r = client.post("/connexion", data={"user_id": people["Karim"]})
    assert r.status_code == 303 and "Karim" in client.get("/").text
    client.post("/deconnexion")
    assert client.get("/").status_code == 303


def test_prenom_inconnu_ou_cookie_falsifie(client, people):
    assert client.post("/connexion", data={"user_id": 999}).headers["location"] == "/connexion"
    client.cookies.set("session", f"{people['Léa']}.faux")
    assert client.get("/").status_code == 303


def test_inscription_garde_la_rue_pas_le_numero(client, conn):
    r = client.post("/inscription", data=LEA)
    assert r.status_code == 303 and r.headers["location"] == "/"
    user = conn.execute("SELECT * FROM user").fetchone()
    assert (user["name"], user["address"]) == ("Léa", "Rue Paul Bellamy, 44000 Nantes")
    assert (user["lat"], user["lon"]) == (47.226, -1.556)  # arrondi à ~100 m
    assert client.get("/").status_code == 200


def test_inscription_refusee_garde_la_saisie(client, conn):
    r = client.post("/inscription", data={"name": "Léa", "address": "rue Inconnue", "contact": "06"})
    assert r.status_code == 400
    assert "introuvable" in r.text and "numéro de téléphone ou un e-mail" in r.text and "rue Inconnue" in r.text
    assert conn.execute("SELECT count(*) FROM user").fetchone()[0] == 0


def test_adresse_ambigue_a_choisir(client, conn):
    r = client.post("/inscription", data={**LEA, "address": "rue de la Paix"})
    assert r.status_code == 400 and "Touche la tienne" in r.text
    assert 'data-label="Place de la Paix, 44000 Nantes"' in r.text
    assert client.post("/inscription", data={**LEA, "address": "Rue de la Paix, 44000 Nantes"}).status_code == 303
    assert conn.execute("SELECT lat FROM user").fetchone()[0] == 47.215


def test_adresse_refusee_par_le_service(client, conn, monkeypatch):
    def refuse(_params):
        raise urllib.error.HTTPError("", 400, "Bad Request", {}, None)

    monkeypatch.setattr(geo, "_fetch", refuse)
    assert "introuvable" in client.post("/inscription", data={**LEA, "address": "((("}).text


def test_inscription_sans_geocodage(client, conn, monkeypatch):
    def down(_params):
        raise OSError

    monkeypatch.setattr(geo, "_fetch", down)
    assert client.get("/partials/adresses?address=rue+Paul").text.strip() == ""
    assert client.post("/inscription", data=LEA).status_code == 303
    user = conn.execute("SELECT * FROM user").fetchone()
    assert user["address"] == "rue Paul Bellamy, Nantes" and user["lat"] is None
    assert client.get("/").status_code == 200


def test_suggestions_d_adresse(client):
    r = client.get("/partials/adresses?address=12+rue+cr%C3%A9billon")
    assert "Rue Crébillon, 44000 Nantes" in r.text and "<html" not in r.text
    assert client.get("/partials/adresses?address=12").text.strip() == ""


def test_profil(logged, conn):
    c = logged("Karim")
    assert "k@exemple.fr" in c.get("/profil").text
    assert c.post("/profil", data={**LEA, "name": ""}).status_code == 400
    assert c.post("/profil", data={**LEA, "name": "Karim B."}).status_code == 303
    assert conn.execute("SELECT address FROM user WHERE name = 'Karim B.'").fetchone()[0].startswith("Rue Paul")


def test_numero_retire():
    for given, kept in {
        "12 rue des Lilas": "rue des Lilas",
        "3 avenue Foch": "avenue Foch",
        "7b, rue X": "rue X",
        "44000 Nantes": "44000 Nantes",
        "rue du 8 mai 1945": "rue du 8 mai 1945",
    }.items():
        assert geo.without_number(given) == kept


def test_distances():
    assert [geo.distance_fr(m) for m in (20, 340, 1000, 1540, 12_300)] == [
        "tout près",
        "à 300 m",
        "à 1 km",
        "à 1,5 km",
        "à 12 km",
    ]
