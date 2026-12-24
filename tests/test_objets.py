"""Les objets : ce que voient les voisins, ajout, photo, modification, suppression."""

from io import BytesIO

import pytest
from PIL import Image

from app import catalogue, photos


def picture(size=(1600, 1200), exif=None):
    out = BytesIO()
    Image.new("RGB", size, "red").save(out, "JPEG", **({"exif": exif} if exif else {}))
    return out.getvalue()


def test_accueil_vide(logged):
    assert "encore rien ajouté" in logged("Léa").get("/").text


def test_accueil_du_plus_proche_au_plus_loin(logged, add_item):
    add_item("Zoé", "Tente")  # position inconnue : à la fin
    add_item("Karim", "Perceuse")
    add_item("Léa", "Gaufrier")
    page = logged("Léa").get("/").text
    assert "Gaufrier" not in page  # les siens sont dans Mes objets
    assert page.index("Perceuse") < page.index("Tente")
    assert "à 1,5 km" in page and "chez Zoé" in page


@pytest.mark.parametrize(
    "query, found",
    [
        ("q=perc", True),
        ("q=METAL", True),  # description, sans accent ni majuscule
        ("tag=Bricolage", True),
        ("q=tente", False),
        ("tag=Jardin", False),
        ("q=%22*%28", False),  # la syntaxe FTS5 n'est pas interprétée
    ],
)
def test_recherche(logged, add_item, query, found):
    add_item("Karim", "Perceuse", ["Bricolage"], "Avec forets à métal")
    r = logged("Léa").get(f"/partials/objets?{query}", headers={"HX-Request": "true"})
    assert r.status_code == 200 and "<html" not in r.text
    assert ("Perceuse" in r.text) is found
    assert r.headers["hx-replace-url"].startswith("/?")


def test_voir_plus(logged, add_item):
    for i in range(catalogue.PAGE_SIZE + 1):
        add_item("Karim", f"Objet n{i}.", ["Jeux & co"])
    c = logged("Léa")
    assert "tag=Jeux+%26+co&amp;page=2" in c.get("/?tag=Jeux %26 co").text
    second = c.get("/partials/objets?page=2").text
    assert "Objet n0." in second and "Voir plus" not in second


def test_ajout_avec_photo_et_tags(logged, conn, data_dir):
    exif = Image.Exif()
    exif[0x0112] = 6  # prise en portrait
    exif.get_ifd(0x8825)[1] = "N"  # position GPS
    r = logged("Léa").post(
        "/objets",
        data={"name": "Appareil à raclette", "tag": ["Cuisine", "Électroménager"], "extra": "hiver, cuisine , "},
        files={"photo": ("a.jpg", picture(exif=exif), "image/jpeg")},
    )
    assert r.status_code == 303
    page = logged("Karim").get(r.headers["location"]).text
    assert all(t in page for t in ("Appareil à raclette", "Cuisine", "Électroménager", "Hiver"))
    assert conn.execute("SELECT count(*) FROM item_tag").fetchone()[0] == 3
    name = conn.execute("SELECT photo FROM item").fetchone()[0]
    with Image.open(photos.folder() / name) as saved:
        assert saved.format == "WEBP" and saved.size == (750, 1000)
        assert not saved.getexif()
    assert logged("Karim").get(f"/photos/{name}").headers["content-type"] == "image/webp"


def test_ajout_refuse(logged, conn):
    c = logged("Léa")
    r = c.post("/objets", data={"name": "Pelle"})
    assert r.status_code == 400 and "au moins un tag" in r.text and 'value="Pelle"' in r.text
    assert "Donne un nom" in c.post("/objets", data={"tag": "Jardin"}).text
    assert "6 tags choisis" in c.post("/objets", data={"name": "Pelle", "extra": "a,b,c,d,e,f"}).text
    r = c.post("/objets", data={"name": "Pelle", "tag": "Jardin"}, files={"photo": ("a.jpg", b"pas une image")})
    assert r.status_code == 400 and "illisible" in r.text
    assert conn.execute("SELECT count(*) FROM item").fetchone()[0] == 0


def test_modifier_remplace_la_photo(logged, conn):
    c = logged("Léa")
    c.post("/objets", data={"name": "Pelle", "tag": "Jardin"}, files={"photo": ("a.jpg", picture())})
    item = conn.execute("SELECT * FROM item").fetchone()
    form = {"name": "Grande pelle", "extra": "Neige"}
    assert "Pelle" in c.get(f"/objets/{item['id']}/modifier").text
    assert c.post(f"/objets/{item['id']}/modifier", data=form).status_code == 303
    assert conn.execute("SELECT photo FROM item").fetchone()[0] == item["photo"]  # sans nouvelle photo : gardée
    c.post(f"/objets/{item['id']}/modifier", data=form, files={"photo": ("b.jpg", picture((50, 50)))})
    assert len(list(photos.folder().iterdir())) == 1
    assert [r["tag"] for r in conn.execute("SELECT tag FROM item_tag")] == ["Neige"]
    assert "Grande pelle" in logged("Karim").get("/?q=grande").text


def test_objet_d_un_autre_intouchable(logged, add_item, conn):
    item_id = add_item("Karim", "Perceuse")
    c = logged("Léa")
    assert c.get(f"/objets/{item_id}/modifier").status_code == 404
    assert c.post(f"/objets/{item_id}/modifier", data={"name": "X", "tag": "Jeux"}).status_code == 404
    assert c.post(f"/objets/{item_id}/supprimer").status_code == 404
    assert conn.execute("SELECT name FROM item").fetchone()[0] == "Perceuse"


def test_supprimer(logged, conn):
    c = logged("Léa")
    c.post("/objets", data={"name": "Pelle", "tag": "Jardin"}, files={"photo": ("a.jpg", picture())})
    assert "Pelle" in c.get("/mes-objets").text
    item_id = conn.execute("SELECT id FROM item").fetchone()[0]
    assert c.post(f"/objets/{item_id}/supprimer").headers["location"] == "/mes-objets"
    assert not list(photos.folder().iterdir()) and "Pelle" not in c.get("/mes-objets").text
    assert c.get(f"/objets/{item_id}").status_code == 404


def test_photo_inconnue(logged):
    assert logged("Léa").get("/photos/..%2Ftest.sqlite3").status_code == 404
    assert logged("Léa").get("/photos/abc.webp").status_code == 404
