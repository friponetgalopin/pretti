"""Bibliothèques figées (vendor.toml) : télécharger depuis le registre npm, vérifier, extraire. Stdlib seulement.

    uv run vendor            télécharge ce qui manque, puis vérifie tout
    uv run vendor --force    retélécharge tout
    uv run vendor --check    vérifie seulement (utilisé par les tests)
    uv run vendor --sha URL  affiche le sha256 d'une archive, pour ajouter une entrée

vendor.toml pin le sha256 de l'archive ; vendor.lock garde l'empreinte des fichiers extraits,
pour vérifier sans réseau que personne n'a modifié une lib à la main.
"""

import hashlib
import io
import json
import shutil
import tarfile
import tomllib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOML = ROOT / "vendor.toml"
LOCK = ROOT / "vendor.lock"


def _entries() -> dict[str, dict]:
    return tomllib.loads(TOML.read_text()) if TOML.exists() else {}


def _tree_hash(path: Path) -> str:
    h = hashlib.sha256()
    files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
    for f in files:
        h.update(str(f.relative_to(path) if path.is_dir() else f.name).encode())
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def _download(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def _fetch(name: str, e: dict) -> None:
    data = _download(e["url"])
    got = hashlib.sha256(data).hexdigest()
    if got != e["sha256"]:
        raise SystemExit(f"✖ {name} : sha256 inattendu {got} (attendu {e['sha256']})")
    dest = ROOT / e["to"]
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        src = e["extract"].rstrip("/")
        members = [m for m in tar.getmembers() if m.isfile() and (m.name == src or m.name.startswith(src + "/"))]
        if not members:
            raise SystemExit(f"✖ {name} : {src} absent de l'archive")
        if dest.exists():
            shutil.rmtree(dest) if dest.is_dir() else dest.unlink()
        for m in members:
            target = dest if m.name == src else dest / m.name[len(src) + 1 :]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(tar.extractfile(m).read())
    print(f"  ✔ {name} {e['version']} → {e['to']}")


def verify() -> list[str]:
    """Problèmes trouvés (liste vide = tout est conforme)."""
    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {}
    problems = []
    for name, e in _entries().items():
        dest = ROOT / e["to"]
        if not dest.exists():
            problems.append(f"{name} : {e['to']} absent (uv run vendor)")
        elif lock.get(name) != _tree_hash(dest):
            problems.append(f"{name} : {e['to']} ne correspond pas à vendor.lock (modifié à la main ?)")
    return problems


def main(args: list[str]) -> int:
    if args[:1] == ["--sha"]:
        print(hashlib.sha256(_download(args[1])).hexdigest())
        return 0
    if args[:1] != ["--check"]:
        lock = json.loads(LOCK.read_text()) if LOCK.exists() else {}
        for name, e in _entries().items():
            if "--force" in args or not (ROOT / e["to"]).exists() or lock.get(name) is None:
                _fetch(name, e)
            lock[name] = _tree_hash(ROOT / e["to"])
        lock = {k: v for k, v in lock.items() if k in _entries()}
        LOCK.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n")
    problems = verify()
    for p in problems:
        print("✖", p)
    if not problems:
        print("✔ vendor conforme")
    return 1 if problems else 0
