# Pretti

`https://pretti.ebgn.fr` · FastAPI + HTMX + Alpine + SQLite, sans build, mis en ligne par `git push`.

## Lancer en local

Il faut seulement [uv](https://docs.astral.sh/uv/), qui installe aussi Python :

```
curl -LsSf https://astral.sh/uv/install.sh | sh    # macOS, Linux
# Windows : powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

uv sync       # dépendances dans .venv
uv run dev    # http://localhost:8000, rechargement auto
```

La base SQLite est dans `data/`, créé au premier lancement : le supprimer repart de zéro.

| Commande | Effet |
|---|---|
| `uv run check` | lint + tests, exactement ce que lance la CI ; un `git push` est refusé s'il échoue |
| `uv run shot` | captures 390×844 et 1280×800 dans `shots/` (la première fois : `uv run playwright install chromium`) |
| `uv run vendor` | télécharge et vérifie les libs JS listées dans `vendor.toml` |
| `git push` sur `main` | vérifie puis met en ligne (STACK.md §13) |

## Code d'accès

Tout le site est derrière un code de 6 caractères, tiré au hasard au premier démarrage. L'afficher : `uv run pretti code`
en local ; en prod :

```
ssh -t root@<IP du VPS> "runuser -u pretti -- env HOME=/home/pretti PRETTI_DATA_DIR=/home/pretti/data bash -c 'cd /home/pretti/app && uv run --frozen --no-dev pretti code'"
```

`code --nouveau` en tire un autre : tout le monde devra le saisir.

## Prendre en main

Lire dans cet ordre :

| Fichier | Rôle |
|---|---|
| [PITCH.md](PITCH.md) | la fiche projet : quoi, pour qui, fini quand, hors scope |
| [COLLABORATION.md](COLLABORATION.md) | le journal : ce qui a été fait et décidé, et pourquoi |
| [TODO.md](TODO.md) | ce qu'il reste à faire, avec une taille XS à XL |
| [REVIEW.md](REVIEW.md) | les retours de la semaine de revue |
| [STACK.md](STACK.md) | la stack technique complète ; §3 (arborescence) et §4 (commandes) pour s'y retrouver |
| [CLAUDE.md](CLAUDE.md) | les consignes de Claude |

Le code : `app/main.py` (application, en-têtes, santé), `app/routes/` (les pages et fragments HTMX),
`app/db.py` (SQLite, migrations), `app/templates/`, `app/static/`, `tests/`.
