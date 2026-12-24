#!/usr/bin/env python3
"""Initialise un projet créé depuis le boilerplate (« Use this template »), ou le met à jour depuis le boilerplate.

    python3 scripts/init_project.py <nom> --titre "Mon projet" [--domaine nom.ebgn.fr]
    python3 scripts/init_project.py --mettre-a-jour <chemin d'un clone du boilerplate>

<nom> : minuscules et chiffres, commence par une lettre (= nom du dépôt, de l'utilisateur Linux, du service
systemd, du paquet Python et du sous-domaine). Stdlib seulement. Voir STACK.md §17.
"""

import argparse
import filecmp
import re
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SELF = Path(__file__).resolve()
NAME = re.compile(r"^[a-z][a-z0-9]{1,29}$")
# Noms d'utilisateurs ou de groupes qui existent déjà sur un VPS Ubuntu (admin donne même sudo).
RESERVES = {"admin", "adm", "sudo", "root", "staff", "users", "www", "daemon", "bin", "sys", "mail", "news", "caddy"}
TEXT = {".py", ".toml", ".md", ".html", ".css", ".js", ".json", ".yml", ".yaml", ".txt", ".svg", ""}
# Fichiers qui parlent des marqueurs __p__… littéralement : jamais modifiés par l'initialisation.
VERBATIM = {"STACK.md", ".claude/hooks/garde_fou.py", "scripts/init_project.py"}
SKIP = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", "data", "shots", "node_modules"}
BOILERPLATE_ONLY = [
    "infra",
    "VERSION",
    ".github/workflows/deploy-commun.yml",
    ".github/workflows/vps.yml",
    ".github/workflows/test.yml",
]
GUARD = "    if: github.repository != 'friponetgalopin/boilerplate'  # le modèle lui-même ne se déploie pas\n"
# Fichiers de règles recopiés tels quels par --mettre-a-jour ; les autres sont seulement signalés s'ils diffèrent.
SYNCED = ["STACK.md", ".claude/hooks/garde_fou.py", ".claude/settings.json", "tests/test_rules.py", "app/vendoring.py"]
COMPARED = ["CLAUDE.md", "app/tasks.py", "app/main.py", "app/web.py", "app/db.py", "app/static/js/sw.js", "vendor.toml"]


def init(name: str, title: str, domain: str) -> None:
    if '"__p__"' not in (ROOT / "pyproject.toml").read_text():
        sys.exit("✖ Projet déjà initialisé (pyproject.toml ne contient plus __p__).")
    version = (ROOT / "VERSION").read_text().strip() if (ROOT / "VERSION").exists() else "?"
    subs = {"__p__": name, "__P__": name.upper(), "__titre__": title, "__domaine__": domain}
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT)
        if path.is_dir() or SKIP & set(rel.parts) or rel.as_posix() in VERBATIM or path.suffix not in TEXT:
            continue
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue
        new = text
        for k, v in subs.items():
            new = new.replace(k, v)
        if new != text:
            path.write_text(new)
    for rel in BOILERPLATE_ONLY:
        target = ROOT / rel
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()
    deploy = ROOT / ".github/workflows/deploy.yml"
    deploy.write_text(deploy.read_text().replace(GUARD, ""))
    claude = ROOT / "CLAUDE.md"
    claude.write_text(
        claude.read_text().replace(
            f"- Projet pas encore initialisé (`{name}` dans pyproject.toml) : suivre STACK.md §17.\n", ""
        )
    )
    readme = ROOT / "README.md"
    readme.write_text(
        readme.read_text().replace(
            '> Modèle non initialisé : `python3 scripts/init_project.py <nom> --titre "…"` (STACK.md §17).\n\n', ""
        )
    )
    journal = ROOT / "COLLABORATION.md"
    journal.write_text(
        journal.read_text().replace(
            "<!-- entrées -->",
            f"<!-- entrées -->\n\n## {date.today().isoformat()} — Création\n\n"
            f"- Projet `{name}` initialisé depuis friponetgalopin/boilerplate v{version}, domaine `{domain}`.\n",
        )
    )
    print(f"✔ Projet {name} initialisé. Ensuite : uv lock && uv run vendor && uv run icons && uv run check")


def update(boilerplate: Path) -> None:
    if not (boilerplate / "STACK.md").exists() or not (boilerplate / "infra").exists():
        sys.exit(f"✖ {boilerplate} n'est pas un clone du boilerplate (STACK.md ou infra/ absent).")
    for rel in SYNCED:
        src, dst = boilerplate / rel, ROOT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        print(f"  recopié  {rel}")
    if (boilerplate / "scripts/init_project.py").exists():
        shutil.copy2(boilerplate / "scripts/init_project.py", SELF)
    for rel in COMPARED:
        if (ROOT / rel).exists() and not filecmp.cmp(boilerplate / rel, ROOT / rel, shallow=False):
            print(f"  diffère  {rel}  (à comparer à la main : diff {boilerplate / rel} {rel})")
    version = (boilerplate / "VERSION").read_text().strip()
    print(f"✔ Mis à jour depuis le boilerplate v{version} : relire le diff, uv run check, puis commit.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("nom", nargs="?")
    ap.add_argument("--titre")
    ap.add_argument("--domaine")
    ap.add_argument("--mettre-a-jour", metavar="BOILERPLATE")
    a = ap.parse_args()
    if a.mettre_a_jour:
        return update(Path(a.mettre_a_jour).resolve())
    if not a.nom or not NAME.match(a.nom):
        sys.exit("Usage : init_project.py <nom> --titre ... (nom : [a-z][a-z0-9]{1,29})")
    if a.nom in RESERVES:
        sys.exit(f"✖ « {a.nom} » est déjà un nom système sur le VPS : choisir un autre nom (le domaine peut rester).")
    init(a.nom, a.titre or a.nom.capitalize(), a.domaine or f"{a.nom}.ebgn.fr")


if __name__ == "__main__":
    main()
