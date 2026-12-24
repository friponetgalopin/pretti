"""Le cycle d'un prêt : demander, accepter ou refuser, rendre ; et qui a le droit de faire quoi."""

import pytest

HTMX = {"HX-Request": "true"}


@pytest.fixture
def drill(add_item):
    return add_item("Karim", "Perceuse")


def status(conn):
    return [r["status"] for r in conn.execute("SELECT status FROM loan ORDER BY id")]


def test_cycle_complet(logged, conn, drill):
    r = logged("Léa").post(f"/objets/{drill}/demander", data={"message": "Pour <samedi> ?"})
    assert r.headers["location"] == "/prets"
    page = logged("Karim").get("/prets").text
    assert "Pour &lt;samedi&gt; ?" in page and "Prêter" in page
    assert "l@exemple.fr" not in page  # le contact attend l'accord
    assert "k@exemple.fr" not in logged("Léa").get("/prets").text

    r = logged("Karim").post("/prets/1/accepter", headers=HTMX)
    assert r.status_code == 200 and "<html" not in r.text and "toast" in r.headers["hx-trigger"]
    assert "mailto:l@exemple.fr" in r.text and 'id="pastille"' in r.text
    assert "mailto:k@exemple.fr" in logged("Léa").get("/partials/prets").text
    assert "Un autre voisin l'a emprunté" in logged("Zoé").get(f"/objets/{drill}").text

    assert logged("Karim").post("/prets/1/rendu").status_code == 303
    assert status(conn) == ["rendu"]
    assert "l@exemple.fr" not in logged("Karim").get("/prets").text
    assert "Demander à Karim" in logged("Léa").get(f"/objets/{drill}").text


def test_demander_deux_fois_ne_compte_qu_une(logged, conn, drill):
    for _ in range(2):
        logged("Léa").post(f"/objets/{drill}/demander")
    assert status(conn) == ["demande"]
    assert "pas encore répondu" in logged("Léa").get(f"/objets/{drill}").text


def test_demande_refusee(logged, conn, drill):
    assert logged("Karim").post(f"/objets/{drill}/demander").status_code == 404  # son propre objet
    assert logged("Léa").post("/objets/999/demander").status_code == 404
    assert status(conn) == []


def test_un_seul_pret_a_la_fois(logged, conn, drill):
    logged("Léa").post(f"/objets/{drill}/demander")
    logged("Zoé").post(f"/objets/{drill}/demander")
    logged("Karim").post("/prets/1/accepter")
    r = logged("Karim").post("/prets/2/accepter", headers=HTMX)
    assert r.status_code == 409 and "déjà prêté" in r.text
    assert status(conn) == ["accepte", "demande"]
    logged("Zoé").post("/prets/2/annuler")
    logged("Zoé").post(f"/objets/{drill}/demander")
    assert status(conn) == ["accepte", "annule"]  # déjà prêté : pas de nouvelle demande


@pytest.mark.parametrize(
    "who, action",
    [("Léa", "accepter"), ("Zoé", "accepter"), ("Zoé", "refuser"), ("Zoé", "annuler"), ("Karim", "rendu")],
)
def test_action_interdite(logged, conn, drill, who, action):
    logged("Léa").post(f"/objets/{drill}/demander")
    assert logged(who).post(f"/prets/1/{action}", headers=HTMX).status_code == 409
    assert status(conn) == ["demande"]


def test_action_inconnue(logged, drill):
    assert logged("Karim").post("/prets/1/voler").status_code == 404


def test_objet_prete_non_supprimable(logged, conn, drill):
    logged("Léa").post(f"/objets/{drill}/demander")
    logged("Karim").post("/prets/1/accepter")
    assert logged("Karim").post(f"/objets/{drill}/supprimer").headers["location"] == f"/objets/{drill}"
    assert conn.execute("SELECT count(*) FROM item").fetchone()[0] == 1


def test_pastille(logged, drill):
    assert 'class="badge" hidden' in logged("Karim").get("/").text
    logged("Léa").post(f"/objets/{drill}/demander")
    assert 'class="badge">1' in logged("Karim").get("/").text
