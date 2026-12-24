"""Les objets prêtés : tags, recherche, lecture."""

import math
import sqlite3

from app import db, geo

# Tag proposé → dessin (static/icons/objets.svg) qui remplace la photo quand il n'y en a pas.
BASE_TAGS = {
    "Cuisine": "cuisine",
    "Électroménager": "electromenager",
    "Bricolage": "bricolage",
    "Jardin": "jardin",
    "Ménage": "menage",
    "Enfants": "enfants",
    "Sport": "sport",
    "Jeux": "jeux",
    "Fête": "fete",
    "Camping": "camping",
    "Livres": "livres",
    "Multimédia": "multimedia",
}
MAX_TAGS = 5
PAGE_SIZE = 24

ITEM = """
SELECT item.*, user.name AS owner, user.address, user.lat, user.lon,
       (SELECT group_concat(tag, ',') FROM item_tag WHERE item_id = item.id) AS tag_list,
       EXISTS (SELECT 1 FROM loan WHERE item_id = item.id AND status = 'accepte') AS lent
FROM item JOIN user ON user.id = item.user_id
"""


def clean_tags(chosen: list[str], extra: str) -> list[str]:
    """Tags cochés + tags écrits à la main (séparés par des virgules), sans doublon, première lettre en majuscule."""
    tags = []
    for raw in [t for value in chosen + [extra] for t in value.split(",")]:
        tag = " ".join(raw.split())[:24]
        tag = tag[:1].upper() + tag[1:]
        if tag and tag.casefold() not in {t.casefold() for t in tags}:
            tags.append(tag)
    return tags


def view(row: sqlite3.Row, me: sqlite3.Row) -> dict:
    """Ligne SQL → ce dont les gabarits ont besoin (tags en liste, dessin, distance)."""
    tags = sorted((row["tag_list"] or "").split(",")) if row["tag_list"] else []
    doodle = next((BASE_TAGS[t] for t in tags if t in BASE_TAGS), "carton")
    return {**dict(row), "tags": tags, "doodle": doodle, "distance": geo.distance_m(me, row)}


def fts_query(q: str) -> str:
    return " ".join('"' + word.replace('"', '""') + '"*' for word in q.split())


def nearby(conn: sqlite3.Connection, me: sqlite3.Row, q: str = "", tag: str = "", page: int = 1) -> tuple[list, bool]:
    """Objets des autres voisins, du plus proche au plus lointain (sans distance : à la fin). → (objets, il en reste)"""
    where, params = ["item.user_id != ?"], [me["id"]]
    if q.strip():
        where.append("item.id IN (SELECT rowid FROM item_fts WHERE item_fts MATCH ?)")
        params.append(fts_query(q))
    if tag:
        where.append("item.id IN (SELECT item_id FROM item_tag WHERE tag = ?)")
        params.append(tag)
    lat, lon = me["lat"], me["lon"]
    ratio = math.cos(math.radians(lat or 0)) ** 2  # un degré de longitude est plus court qu'un degré de latitude
    rows = conn.execute(
        f"""{ITEM} WHERE {" AND ".join(where)}
        ORDER BY (user.lat - ?) * (user.lat - ?) + (user.lon - ?) * (user.lon - ?) * ? NULLS LAST, item.id DESC
        LIMIT ? OFFSET ?""",
        (*params, lat, lat, lon, lon, ratio, PAGE_SIZE + 1, (page - 1) * PAGE_SIZE),
    ).fetchall()
    return [view(r, me) for r in rows[:PAGE_SIZE]], len(rows) > PAGE_SIZE


def tags_nearby(conn: sqlite3.Connection, me: sqlite3.Row) -> list[str]:
    """Tags des objets des autres voisins, les plus utilisés d'abord."""
    rows = conn.execute(
        """SELECT tag FROM item_tag JOIN item ON item.id = item_id WHERE user_id != ?
           GROUP BY tag ORDER BY count(*) DESC, tag""",
        (me["id"],),
    )
    return [r["tag"] for r in rows]


def mine(conn: sqlite3.Connection, me: sqlite3.Row) -> list[dict]:
    rows = conn.execute(f"{ITEM} WHERE item.user_id = ? ORDER BY item.id DESC", (me["id"],))
    return [view(r, me) for r in rows]


def get(conn: sqlite3.Connection, me: sqlite3.Row, item_id: int) -> dict | None:
    row = conn.execute(f"{ITEM} WHERE item.id = ?", (item_id,)).fetchone()
    return view(row, me) if row else None


def save(conn: sqlite3.Connection, me: sqlite3.Row, item_id: int | None, fields: dict, tags: list[str]) -> int:
    """Crée (item_id None) ou modifie un objet et ses tags, d'un seul coup."""
    values = (fields["name"], fields["description"], fields["photo"])
    with db.transaction(conn):
        if item_id is None:
            item_id = conn.execute(
                "INSERT INTO item(name, description, photo, user_id) VALUES (?, ?, ?, ?)", (*values, me["id"])
            ).lastrowid
        else:
            conn.execute("UPDATE item SET name = ?, description = ?, photo = ? WHERE id = ?", (*values, item_id))
            conn.execute("DELETE FROM item_tag WHERE item_id = ?", (item_id,))
        conn.executemany("INSERT INTO item_tag(item_id, tag) VALUES (?, ?)", [(item_id, t) for t in tags])
    return item_id
