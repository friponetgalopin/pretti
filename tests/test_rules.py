"""Règles de la stack vérifiées à chaque `uv run check` (et donc en CI). Ne pas les assouplir pour faire
passer un test : corriger le code, ou consigner l'exception dans COLLABORATION.md et l'ajouter ici."""

import re
from pathlib import Path

from app import vendoring

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
TEMPLATES = list((APP / "templates").rglob("*.html"))
FRONT = TEMPLATES + list((APP / "static").rglob("*.css")) + [p for p in (APP / "static/js").rglob("*.js")]
CDN = re.compile(r"https?://[^\"' )]*(unpkg|jsdelivr|cdnjs|googleapis|gstatic|cloudflare|bootstrapcdn|tailwindcss)")
MAX_LINES = 400


def test_aucun_cdn():
    bad = [str(p.relative_to(ROOT)) for p in FRONT if CDN.search(p.read_text())]
    assert not bad, f"Ressource externe (CDN) : {bad}. Tout est vendorisé (uv run vendor)."


def test_pas_de_style_ni_de_script_inline():
    for p in TEMPLATES:
        text = p.read_text()
        assert not re.search(r"\sstyle=", text), f"{p.name} : attribut style= (utiliser une classe CSS)"
        assert not re.search(r"\son[a-z]+=", text), f"{p.name} : gestionnaire on…= inline (composant Alpine)"
        assert "hx-on" not in text, f"{p.name} : hx-on (interdit sous CSP, passer par app.js)"
        for script in re.findall(r"<script\b[^>]*>", text):
            assert "src=" in script or "application/ld+json" in script or "importmap" in script, (
                f"{p.name} : <script> inline ({script})"
            )


def test_pas_de_node_hors_mobile():
    found = [
        str(p.relative_to(ROOT))
        for p in ROOT.rglob("package.json")
        if not {"node_modules", ".venv", ".git"} & set(p.parts) and p.parts[len(ROOT.parts)] != "mobile"
    ]
    assert not found, f"package.json hors de mobile/ : {found}"


def test_fichiers_courts():
    files = list(APP.rglob("*.py")) + TEMPLATES + list((APP / "static/css").rglob("*.css"))
    files += [p for p in (APP / "static/js").rglob("*.js")]
    long = [f"{p.relative_to(ROOT)} ({n})" for p in files if (n := len(p.read_text().splitlines())) > MAX_LINES]
    assert not long, f"Fichiers de plus de {MAX_LINES} lignes, à découper : {long}"


def test_vendor_conforme():
    assert not vendoring.verify(), vendoring.verify()
