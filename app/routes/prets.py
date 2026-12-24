"""Les prêts : demander un objet, accepter, refuser, annuler, noter le retour."""

import json
import sqlite3

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

from app import catalogue, db
from app.auth import require_user
from app.web import flash, is_htmx, render

router = APIRouter()

# action → (statut attendu, nouveau statut, qui peut le faire, message)
ACTIONS = {
    "accepter": ("demande", "accepte", "owner", "C'est d'accord. Vos contacts sont affichés pour vous organiser."),
    "refuser": ("demande", "refuse", "owner", "Demande refusée."),
    "annuler": ("demande", "annule", "borrower", "Demande annulée."),
    "rendu": ("accepte", "rendu", "owner", "Retour noté. L'objet est de nouveau disponible."),
}
ALLOWED = {  # la condition qui dit que ce prêt concerne bien cette personne
    "owner": "item_id IN (SELECT id FROM item WHERE user_id = ?)",
    "borrower": "user_id = ?",
}


def loans(conn: sqlite3.Connection, me: sqlite3.Row, side: str) -> list[dict]:
    """Prêts où je suis « owner » (mes objets) ou « borrower », en cours d'abord, avec l'autre personne (other_*)."""
    mine, other = ("item.user_id", "loan.user_id") if side == "owner" else ("loan.user_id", "item.user_id")
    rows = conn.execute(
        f"""SELECT loan.*, item.name AS item_name, item.photo, other.name AS other_name, other.address AS other_address,
                   CASE WHEN loan.status = 'accepte' THEN other.contact END AS other_contact,
                   (SELECT group_concat(tag, ',') FROM item_tag WHERE item_id = item.id) AS tag_list,
                   other.lat, other.lon
            FROM loan JOIN item ON item.id = loan.item_id JOIN user AS other ON other.id = {other}
            WHERE {mine} = ?
            ORDER BY CASE loan.status WHEN 'demande' THEN 0 WHEN 'accepte' THEN 1 ELSE 2 END, loan.updated_at DESC
            LIMIT 50""",
        (me["id"],),
    )
    return [catalogue.view(r, me) for r in rows]


def lists(conn, me) -> dict:
    return {"received": loans(conn, me, "owner"), "asked": loans(conn, me, "borrower")}


@router.get("/prets")
def loans_page(request: Request, conn=Depends(db.get_db), user=Depends(require_user)):
    return render(request, "prets.html", **lists(conn, user))


@router.get("/partials/prets")
def loans_partial(request: Request, conn=Depends(db.get_db), user=Depends(require_user)):
    return render(request, "partials/_prets.html", **lists(conn, user))


@router.post("/objets/{item_id}/demander")
def ask(item_id: int, message: str = Form(""), conn=Depends(db.get_db), user=Depends(require_user)):
    item = catalogue.get(conn, user, item_id)
    if item is None or item["user_id"] == user["id"]:
        raise HTTPException(404, "Cet objet n'est pas disponible.")
    if item["lent"]:
        back = RedirectResponse(f"/objets/{item_id}", status_code=303)
        return flash(back, "Trop tard : cet objet vient d'être prêté à quelqu'un d'autre.")
    conn.execute(  # une demande déjà en attente reste telle quelle (double appui)
        "INSERT OR IGNORE INTO loan(item_id, user_id, message) VALUES (?, ?, ?)",
        (item_id, user["id"], message.strip()[:300]),
    )
    return flash(RedirectResponse("/prets", status_code=303), f"Demande envoyée à {item['owner']}.")


@router.post("/prets/{loan_id}/{action}")
def act(request: Request, loan_id: int, action: str, conn=Depends(db.get_db), user=Depends(require_user)):
    if action not in ACTIONS:
        raise HTTPException(404, "Action inconnue.")
    expected, status, who, message = ACTIONS[action]
    try:
        changed = conn.execute(
            f"""UPDATE loan SET status = ?, updated_at = datetime('now')
                WHERE id = ? AND status = ? AND {ALLOWED[who]}""",
            (status, loan_id, expected, user["id"]),
        ).rowcount
    except sqlite3.IntegrityError as e:  # index loan_un_seul_pret
        raise HTTPException(409, "Cet objet est déjà prêté. Note d'abord son retour.") from e
    if not changed:
        raise HTTPException(409, "Cette demande a changé entre-temps. Recharge la page.")
    if not is_htmx(request):
        return flash(RedirectResponse("/prets", status_code=303), message)
    response = render(request, "partials/_prets.html", user=require_user(request, conn), **lists(conn, user))
    response.headers["HX-Trigger"] = json.dumps({"toast": message})
    return response
