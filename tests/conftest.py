import pytest
from fastapi.testclient import TestClient

from app import auth, catalogue, config, db, geo
from app.main import app


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    """Base temporaire : chaque test part d'un DATA_DIR vide."""
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.sqlite3")
    monkeypatch.setattr(geo, "_fetch", fake_geocoder)
    db.init()
    return tmp_path


PLACES = {
    "bellamy": ("Rue Paul Bellamy", 47.2261, -1.5561),
    "crébillon": ("Rue Crébillon", 47.2131, -1.5612),
    "rue de la paix": ("Rue de la Paix", 47.2151, -1.5552),
    "paix": ("Place de la Paix", 47.2301, -1.5702),
}


def fake_geocoder(params):
    """Même forme que la réponse de data.geopf.fr, sans réseau."""
    found = [v for k, v in PLACES.items() if k in params["q"].lower()]
    return {
        "features": [
            {
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {"type": "street", "name": name, "postcode": "44000", "city": "Nantes"},
            }
            for name, lat, lon in found
        ]
    }


@pytest.fixture
def visitor(data_dir):
    """Quelqu'un qui n'a pas encore donné le code."""
    with TestClient(app, follow_redirects=False) as c:
        yield c


@pytest.fixture
def client(visitor, conn):
    """Le code est donné, le prénom pas encore choisi."""
    visitor.post("/code", data={"code": db.setting(conn, "access_code")})
    return visitor


@pytest.fixture
def people(conn):
    """Léa et Karim à ~1,5 km l'un de l'autre, Zoé sans position."""
    rows = [("Léa", 47.226, -1.556), ("Karim", 47.213, -1.561), ("Zoé", None, None)]
    return {
        name: conn.execute(
            "INSERT INTO user(name, address, lat, lon, contact) VALUES (?, 'Rue X, 44000 Nantes', ?, ?, ?)",
            (name, lat, lon, f"{name[0].lower()}@exemple.fr"),
        ).lastrowid
        for name, lat, lon in rows
    }


@pytest.fixture
def logged(client, conn, people):
    """logged("Léa") → le client agit au nom de Léa."""

    def become(name):
        client.cookies.delete(auth.COOKIE)
        client.cookies.set(auth.COOKIE, auth.session_value(conn, people[name]))
        return client

    return become


@pytest.fixture
def add_item(conn, people):
    def add(owner, name, tags=("Cuisine",), description="", photo=None):
        fields = {"name": name, "description": description, "photo": photo}
        return catalogue.save(conn, {"id": people[owner]}, None, fields, list(tags))

    return add


@pytest.fixture
def conn(data_dir):
    c = db.connect()
    yield c
    c.close()
