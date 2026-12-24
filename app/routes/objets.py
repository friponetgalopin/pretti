"""Les objets : autour de moi, fiche, ajout, modification, photo."""

import sqlite3
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse

from app import catalogue, db, photos
from app.auth import require_user
from app.web import flash, render

router = APIRouter()


@router.get("/")
def home(request: Request, q: str = "", tag: str = "", conn=Depends(db.get_db), user=Depends(require_user)):
    items, more = catalogue.nearby(conn, user, q, tag)
    tags = catalogue.tags_nearby(conn, user)
    return render(request, "index.html", items=items, more=more, page=1, q=q, tag=tag, tags=tags)


@router.get("/partials/objets")
def items_partial(
    request: Request,
    q: str = "",
    tag: str = "",
    page: int = 1,
    conn=Depends(db.get_db),
    user=Depends(require_user),
):
    page = min(max(page, 1), 10_000)
    items, more = catalogue.nearby(conn, user, q, tag, page)
    template = "partials/_objets.html" if page == 1 else "partials/_objets_suite.html"
    response = render(request, template, items=items, more=more, page=page, q=q, tag=tag)
    if page == 1:  # le filtre reste dans l'adresse : on le retrouve en revenant d'une fiche
        filters = urlencode({k: v for k, v in (("q", q), ("tag", tag)) if v})
        response.headers["HX-Replace-Url"] = f"/?{filters}" if filters else "/"
    return response


@router.get("/mes-objets")
def my_items(request: Request, conn=Depends(db.get_db), user=Depends(require_user)):
    return render(request, "mes_objets.html", items=catalogue.mine(conn, user))


def form_page(request: Request, item: dict, errors: dict, status_code: int = 200):
    extra = ", ".join(t for t in item.get("tags", []) if t not in catalogue.BASE_TAGS)
    return render(
        request,
        "objet_form.html",
        status_code=status_code,
        item=item,
        errors=errors,
        base_tags=catalogue.BASE_TAGS,
        extra=extra,
    )


def save_form(
    request: Request, conn, user, item: dict, name: str, description: str, tags: list, photo
) -> RedirectResponse:
    """Vérifie et enregistre le formulaire d'ajout ou de modification (item sans id = ajout)."""
    old_photo = item.get("photo")
    item = {**item, "name": " ".join(name.split())[:60], "description": description.strip()[:500], "tags": tags}
    errors = {}
    if not item["name"]:
        errors["name"] = "Donne un nom à l'objet."
    if not tags:
        errors["tags"] = "Choisis au moins un tag : c'est ce qui aide tes voisins à le trouver."
    elif len(tags) > catalogue.MAX_TAGS:
        errors["tags"] = f"{len(tags)} tags choisis, {catalogue.MAX_TAGS} au maximum. Enlèves-en."
    if not errors and photo and photo.filename:
        try:
            item["photo"] = photos.save(photo.file)
        except photos.Unreadable:
            errors["photo"] = "Cette image est illisible. Essaie une photo JPEG, PNG ou WebP."
    if errors:
        return form_page(request, item, errors, status_code=400)
    item_id = catalogue.save(conn, user, item.get("id"), {"photo": None, **item}, tags)
    if item.get("photo") != old_photo:
        photos.delete(old_photo)
    message = "Objet modifié." if item.get("id") else "Objet ajouté. Tes voisins peuvent te le demander."
    return flash(RedirectResponse(f"/objets/{item_id}", status_code=303), message)


@router.get("/objets/nouveau")
def new_page(request: Request, user=Depends(require_user)):
    return form_page(request, {}, {})


@router.post("/objets")
def create(
    request: Request,
    name: str = Form(""),
    description: str = Form(""),
    tag: list[str] = Form([]),
    extra: str = Form(""),
    photo: UploadFile | None = File(None),
    conn=Depends(db.get_db),
    user=Depends(require_user),
):
    return save_form(request, conn, user, {}, name, description, catalogue.clean_tags(tag, extra), photo)


def visible_item(item_id: int, conn=Depends(db.get_db), user=Depends(require_user)) -> dict:
    item = catalogue.get(conn, user, item_id)
    if item is None:
        raise HTTPException(404, "Cet objet n'existe plus.")
    return item


def own_item(item: dict = Depends(visible_item), user=Depends(require_user)) -> dict:
    if item["user_id"] != user["id"]:
        raise HTTPException(404, "Cet objet n'est pas à toi.")
    return item


@router.get("/objets/{item_id}")
def item_page(
    request: Request, item: dict = Depends(visible_item), conn=Depends(db.get_db), user=Depends(require_user)
):
    loan = conn.execute(
        "SELECT * FROM loan WHERE item_id = ? AND user_id = ? AND status IN ('demande', 'accepte')",
        (item["id"], user["id"]),
    ).fetchone()
    return render(request, "objet.html", item=item, loan=loan)


@router.get("/objets/{item_id}/modifier")
def edit_page(request: Request, item: dict = Depends(own_item)):
    return form_page(request, item, {})


@router.post("/objets/{item_id}/modifier")
def edit(
    request: Request,
    item: dict = Depends(own_item),
    name: str = Form(""),
    description: str = Form(""),
    tag: list[str] = Form([]),
    extra: str = Form(""),
    photo: UploadFile | None = File(None),
    conn=Depends(db.get_db),
    user=Depends(require_user),
):
    return save_form(request, conn, user, item, name, description, catalogue.clean_tags(tag, extra), photo)


@router.post("/objets/{item_id}/supprimer")
def delete(item: dict = Depends(own_item), conn: sqlite3.Connection = Depends(db.get_db)):
    deleted = conn.execute(  # une seule requête : un prêt accepté entre-temps garde l'objet
        """DELETE FROM item WHERE id = ?
           AND NOT EXISTS (SELECT 1 FROM loan WHERE item_id = item.id AND status = 'accepte')""",
        (item["id"],),
    ).rowcount
    if not deleted:
        message = "Cet objet est prêté : note son retour dans Prêts avant de le supprimer."
        return flash(RedirectResponse(f"/objets/{item['id']}", status_code=303), message)
    photos.delete(item["photo"])
    return flash(RedirectResponse("/mes-objets", status_code=303), f"« {item['name']} » est supprimé.")


@router.get("/photos/{name}")
def photo_file(name: str, conn=Depends(db.get_db), user=Depends(require_user)):
    known = conn.execute("SELECT 1 FROM item WHERE photo = ?", (name,)).fetchone()
    if not known or not (photos.folder() / name).is_file():
        raise HTTPException(404, "Photo introuvable.")
    headers = {"Cache-Control": "private, max-age=31536000, immutable"}  # un nouveau fichier = un nouveau nom
    return FileResponse(photos.folder() / name, media_type="image/webp", headers=headers)
