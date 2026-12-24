#!/usr/bin/env python3
"""Garde-fou de la stack : hook PreToolUse de Claude Code (Write/Edit/MultiEdit et Bash).

Bloque (exit 2, raison sur stderr, renvoyée à Claude) :
- package.json & co hors de mobile/ ; fichiers de config Tailwind ;
- une URL de CDN dans app/ ; style=, on…=, hx-on ou <script> inline dans un gabarit ;
- npm/npx/yarn/pnpm/bun hors de mobile/ ;
- `git push` tant que `uv run check` n'est pas vert.
Vit dans .claude/hooks/ de chaque projet, branché par .claude/settings.json (STACK.md §1 et §17).
Toute erreur interne laisse passer (exit 0) : un garde-fou cassé ne doit pas bloquer le travail.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

NODE_FILES = {"package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "bun.lock"}
CDN = re.compile(r"https?://[^\"' )]*(unpkg|jsdelivr|cdnjs|googleapis|gstatic|bootstrapcdn|tailwindcss)")
NODE_CMD = re.compile(r"(^|[;&|\s(])(npm|npx|yarn|pnpm|bunx?)\s")


def block(reason: str) -> None:
    print(f"Bloqué par le garde-fou de la stack : {reason}", file=sys.stderr)
    sys.exit(2)


def check_write(root: Path, tool_input: dict) -> None:
    path = Path(tool_input.get("file_path", ""))
    try:
        rel = path.resolve().relative_to(root)
    except ValueError:
        return  # hors du projet
    parts = rel.parts
    text = tool_input.get("content") or tool_input.get("new_string") or ""
    text += "".join(e.get("new_string", "") for e in tool_input.get("edits", []) or [])

    if rel.name in NODE_FILES and parts[0] != "mobile":
        block(f"{rel} : pas de Node hors de mobile/ (stack sans build).")
    if rel.name.startswith("tailwind.config"):
        block("Tailwind est retiré de la stack : CSS pur avec les variables de tokens.")
    if parts[0] == "app" and rel.suffix in {".html", ".css", ".js"} and CDN.search(text):
        block(f"{rel} : URL de CDN. Ajouter la lib à vendor.toml puis `uv run vendor`.")
    if parts[:2] == ("app", "templates") and rel.suffix == ".html":
        if re.search(r"\sstyle=", text):
            block(f"{rel} : attribut style= (CSP stricte) ; utiliser une classe dans app/static/css/.")
        if re.search(r"\son[a-z]+=", text) or "hx-on" in text:
            block(f"{rel} : gestionnaire inline (onclick=, hx-on) ; passer par un composant dans app.js.")
        for tag in re.findall(r"<script\b[^>]*>", text):
            if "src=" not in tag and "ld+json" not in tag and "importmap" not in tag:  # importmap : STACK.md §10
                block(f"{rel} : <script> inline ; le code va dans app/static/js/.")


def check_bash(root: Path, command: str) -> None:
    if NODE_CMD.search(command) and "mobile" not in command:
        block("npm/npx/yarn/pnpm/bun seulement dans mobile/ (ex. `cd mobile && npm ci`).")
    pyproject = root / "pyproject.toml"
    # Le boilerplate non initialisé (__p__) ne se teste pas tel quel : son workflow « test » le fait sur une copie.
    if re.search(r"\bgit\s+push\b", command) and pyproject.exists() and '"__p__"' not in pyproject.read_text():
        r = subprocess.run(["uv", "run", "check"], cwd=root, capture_output=True, text=True, timeout=540)
        if r.returncode != 0:
            tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-25:])
            block(f"`uv run check` échoue, push refusé. Corriger puis relancer.\n{tail}")


def main() -> None:
    try:
        event = json.load(sys.stdin)
        root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".").resolve()
        tool, tool_input = event.get("tool_name", ""), event.get("tool_input", {}) or {}
        if tool in {"Write", "Edit", "MultiEdit"}:
            check_write(root, tool_input)
        elif tool == "Bash":
            check_bash(root, tool_input.get("command", ""))
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)


if __name__ == "__main__":
    main()
