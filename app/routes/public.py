"""Pages publiques. Un fichier par zone (public.py, admin.py…), trois sortes de routes :
page complète, fragment HTMX (/partials/…), action de formulaire (POST → 303 ou re-rendu avec erreur)."""

from fastapi import APIRouter, Request

from app.web import render

router = APIRouter()


@router.get("/")
def home(request: Request):
    return render(request, "index.html")
