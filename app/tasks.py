"""Tâches de dev, identiques sous Linux, macOS et Windows : uv run dev | check | test | fmt | shot | vendor | icons."""

import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from contextlib import contextmanager, suppress
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def _run(*cmd: str) -> int:
    return subprocess.call(list(cmd), cwd=ROOT)


def dev() -> None:
    """Serveur local en HTTP, rechargement automatique. Données dans ./data. Port : PORT=8010 uv run dev."""
    port = os.environ.get("PORT", "8000")
    print(f"\n  → http://localhost:{port}   (Ctrl+C pour arrêter)\n", flush=True)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    with suppress(KeyboardInterrupt):
        _run(PY, "-m", "uvicorn", "app.main:app", "--reload", "--host", "0.0.0.0", "--port", port)


def check() -> None:
    """Exactement ce que lance la CI : lint, format, tests (dont les règles de la stack)."""
    for cmd in (
        (PY, "-m", "ruff", "check", "."),
        (PY, "-m", "ruff", "format", "--check", "."),
        (PY, "-m", "pytest", "-q"),
    ):
        if code := _run(*cmd):
            print(f"\n✖ Échec : {' '.join(cmd[2:])}  (corrections automatiques : uv run fmt)")
            sys.exit(code)
    print("\n✔ check vert")


def test() -> None:
    sys.exit(_run(PY, "-m", "pytest", "-q", *sys.argv[1:]))


def fmt() -> None:
    _run(PY, "-m", "ruff", "check", "--fix", ".")
    sys.exit(_run(PY, "-m", "ruff", "format", "."))


def vendor() -> None:
    from app import vendoring

    sys.exit(vendoring.main(sys.argv[1:]))


# ——— captures et icônes (Playwright) ———


def _browser(p):
    preinstalled = Path("/opt/pw-browsers/chromium")  # environnements cloud Claude
    exe = os.environ.get("CHROMIUM") or (str(preinstalled) if preinstalled.is_file() else None)
    try:
        return p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
    except Exception as e:  # navigateur absent
        sys.exit(f"Chromium introuvable ({e.__class__.__name__}). Lance une fois : uv run playwright install chromium")


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextmanager
def _server():
    port = _free_port()
    proc = subprocess.Popen(
        [PY, "-m", "uvicorn", "app.main:app", "--port", str(port)],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(url + "/healthz", timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def _dev_cookies() -> dict[str, str]:
    """Code donné et premier voisin de ./data connecté : sinon les captures ne montrent que la page du code."""
    from app import acces, auth, db

    db.init()
    conn = db.connect()
    row = conn.execute("SELECT min(id) AS id FROM user").fetchone()
    cookies = {acces.COOKIE: acces.cookie_value(conn), auth.COOKIE: auth.session_value(conn, row["id"] or 0)}
    conn.close()
    return cookies


def shot() -> None:
    """uv run shot [/chemin ...] → shots/<page>-mobile.png (390×844) et -desktop.png (1280×800)."""
    from playwright.sync_api import sync_playwright

    pages = sys.argv[1:] or ["/"]
    out = ROOT / "shots"
    out.mkdir(exist_ok=True)
    with _server() as url, sync_playwright() as p:
        browser = _browser(p)
        cookies = [{"name": k, "value": v, "url": url} for k, v in _dev_cookies().items()]
        for path in pages:
            slug = path.strip("/").replace("/", "-") or "accueil"
            for label, w, h in (("mobile", 390, 844), ("desktop", 1280, 800)):
                page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
                page.context.add_cookies(cookies)
                page.goto(url + path, wait_until="networkidle")
                page.wait_for_timeout(int(os.environ.get("SHOT_WAIT", "600")))
                page.screenshot(path=out / f"{slug}-{label}.png", full_page=True)
                page.close()
                print(f"  {out.name}/{slug}-{label}.png")
        browser.close()


def icons() -> None:
    """Génère les icônes PWA/iOS depuis app/static/icons/icon.svg (carré, dessin centré)."""
    from playwright.sync_api import sync_playwright

    icons_dir = ROOT / "app/static/icons"
    svg = (icons_dir / "icon.svg").read_text()
    bg = os.environ.get("ICON_BG", "#a9d0e6")
    targets = [  # (fichier, taille, part de la taille occupée par le dessin, fond)
        ("icon-192.png", 192, 1.0, "transparent"),
        ("icon-512.png", 512, 1.0, "transparent"),
        ("icon-maskable-512.png", 512, 0.7, bg),
        ("apple-touch-icon.png", 180, 0.8, bg),
    ]
    with sync_playwright() as p:
        browser = _browser(p)
        for name, size, scale, fill in targets:
            page = browser.new_page(viewport={"width": size, "height": size})
            inner = int(size * scale)
            page.set_content(
                f'<body style="margin:0;display:grid;place-items:center;width:{size}px;height:{size}px;'
                f'background:{fill}"><div style="width:{inner}px;height:{inner}px">{svg}</div>'
                "<style>svg{width:100%;height:100%;display:block}</style></body>"
            )
            page.screenshot(path=icons_dir / name, omit_background=fill == "transparent")
            page.close()
            print(f"  app/static/icons/{name}")
        browser.close()
