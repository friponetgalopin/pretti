"""L'entrée : code d'accès, choix du prénom, inscription, profil."""

import re

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app import acces, auth, db, geo
from app.web import flash, render, safe_next

router = APIRouter()
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
PHONE = re.compile(r"\+?[\d\s.\-()]{8,20}")


@router.get("/code")
def code_page(request: Request, next: str = "/"):
    return render(request, "code.html", next=safe_next(next))


@router.post("/code")
def code_check(request: Request, code: str = Form(""), next: str = Form("/"), conn=Depends(db.get_db)):
    ip = request.client.host
    if wait := acces.minutes_blocked(conn, ip):
        error = f"Trop d'essais. Réessaie dans {wait} min."
        return render(request, "code.html", status_code=429, next=safe_next(next), error=error)
    if not acces.check_code(conn, ip, code):
        error = "Ce n'est pas le bon code. Vérifie-le auprès de la personne qui te l'a donné."
        return render(request, "code.html", status_code=400, next=safe_next(next), error=error, code=code)
    response = RedirectResponse(safe_next(next), status_code=303)
    auth.set_cookie(response, acces.COOKIE, acces.cookie_value(conn))
    return response


def neighbours(conn):
    return conn.execute("SELECT id, name, address FROM user ORDER BY name COLLATE NOCASE").fetchall()


@router.get("/connexion")
def login_page(request: Request, next: str = "/", conn=Depends(db.get_db)):
    users = neighbours(conn)
    if not users:
        return RedirectResponse("/inscription", status_code=303)
    return render(request, "connexion.html", users=users, next=safe_next(next))


@router.post("/connexion")
def login(user_id: int = Form(0), next: str = Form("/"), conn=Depends(db.get_db)):
    row = conn.execute("SELECT name FROM user WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        return RedirectResponse("/connexion", status_code=303)
    response = flash(RedirectResponse(safe_next(next), status_code=303), f"Bonjour {row['name']} !")
    auth.set_cookie(response, auth.COOKIE, auth.session_value(conn, user_id))
    return response


@router.post("/deconnexion")
def logout():
    response = RedirectResponse("/connexion", status_code=303)
    response.delete_cookie(auth.COOKIE)
    return response


def read_profile(name: str, address: str, contact: str) -> tuple[dict, dict]:
    """Nettoie et vérifie le formulaire, localise la rue. → (valeurs, erreurs par champ)"""
    values = {"name": " ".join(name.split())[:40], "address": " ".join(address.split())[:120]}
    values |= {"contact": contact.strip()[:120], "lat": None, "lon": None}
    errors = {}
    if not values["name"]:
        errors["name"] = "Écris ton prénom."
    if not EMAIL.fullmatch(values["contact"]) and not PHONE.fullmatch(values["contact"]):
        errors["contact"] = "Écris un numéro de téléphone ou un e-mail complet."
    if not geo.without_number(address):
        errors["address"] = "Écris ta rue et ta ville."
    else:
        try:
            places = geo.search(address)
        except geo.Unavailable:  # le numéro n'est jamais gardé, même sans le service
            values["address"] = geo.without_number(address)[:120]
        else:
            exact = [p for p in places if p["label"].casefold() == values["address"].casefold()]
            if place := next(iter(exact), places[0] if len(places) == 1 else None):
                values |= {"address": place["label"], "lat": place["lat"], "lon": place["lon"]}
            elif places:  # ne jamais choisir à la place de la personne : la même rue existe dans dix villes
                errors["address"] = "Plusieurs adresses correspondent. Touche la tienne dans la liste."
                values["places"] = places
            else:
                errors["address"] = "Cette adresse est introuvable. Écris ta rue puis ta ville."
    return values, errors


def located(values: dict) -> str:
    if values["lat"] is None:
        return "Ta rue n'a pas pu être localisée : les distances ne s'affichent pas. Réessaie depuis ton profil."
    return f"Adresse retenue : {values['address']}."


@router.get("/inscription")
def signup_page(request: Request):
    return render(request, "inscription.html", values={}, errors={})


@router.post("/inscription")
def signup(
    request: Request,
    name: str = Form(""),
    address: str = Form(""),
    contact: str = Form(""),
    conn=Depends(db.get_db),
):
    values, errors = read_profile(name, address, contact)
    if errors:
        return render(request, "inscription.html", status_code=400, values=values, errors=errors)
    user_id = conn.execute(
        "INSERT INTO user(name, address, contact, lat, lon) VALUES (:name, :address, :contact, :lat, :lon)", values
    ).lastrowid
    response = flash(RedirectResponse("/", status_code=303), f"Bienvenue {values['name']} ! {located(values)}")
    auth.set_cookie(response, auth.COOKIE, auth.session_value(conn, user_id))
    return response


@router.get("/partials/adresses")
def addresses(request: Request, address: str = ""):
    try:
        places = geo.search(address)
    except geo.Unavailable:  # l'enregistrement reste possible sans suggestion
        places = []
    return render(request, "partials/_adresses.html", places=places)


@router.get("/profil")
def profile_page(request: Request, user=Depends(auth.require_user)):
    return render(request, "profil.html", values=user, errors={})


@router.post("/profil")
def profile(
    request: Request,
    name: str = Form(""),
    address: str = Form(""),
    contact: str = Form(""),
    conn=Depends(db.get_db),
    user=Depends(auth.require_user),
):
    values, errors = read_profile(name, address, contact)
    if errors:
        return render(request, "profil.html", status_code=400, values=values, errors=errors)
    conn.execute(
        "UPDATE user SET name = :name, address = :address, contact = :contact, lat = :lat, lon = :lon WHERE id = :id",
        {**values, "id": user["id"]},
    )
    return flash(RedirectResponse("/profil", status_code=303), f"Profil enregistré. {located(values)}")
