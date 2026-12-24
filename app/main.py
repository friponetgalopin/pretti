"""Application : montages, en-têtes de sécurité et de cache, santé, robots, PWA."""

from contextlib import asynccontextmanager
from http import HTTPStatus
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import acces, config, db
from app.auth import LoginRequired
from app.routes import entree, objets, prets
from app.web import STATIC, is_htmx, render

# Tout est servi par l'application elle-même : aucun CDN, aucun script ni style inline.
CSP = "; ".join(
    [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self'",
        "img-src 'self' data: blob:",
        "font-src 'self'",
        "connect-src 'self'",
        "manifest-src 'self'",
        "worker-src 'self'",
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ]
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init()
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
for zone in (entree, objets, prets):
    app.include_router(zone.router)

MAX_BODY = 15 * 1024 * 1024  # une photo de téléphone pleine taille ; même limite dans app.js (composant photo)


def send_to(request: Request, page: str):
    """Renvoie vers le code ou le choix du prénom, puis de retour à la page demandée."""
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": "Accès refusé."}, status_code=401)
    if is_htmx(request):
        return Response(headers={"HX-Redirect": page})
    back = f"?next={quote(request.url.path)}" if request.method == "GET" and request.url.path != "/" else ""
    return RedirectResponse(page + back, status_code=303)


@app.middleware("http")
async def lock(request: Request, call_next):
    if not await run_in_threadpool(acces.allowed, request):
        return send_to(request, "/code")
    size = request.headers.get("content-length", "0")
    if not size.isdecimal() or int(size) > MAX_BODY:
        return await http_error(request, HTTPException(413, "Photo trop lourde : 15 Mo au maximum."))
    return await call_next(request)


@app.exception_handler(LoginRequired)
async def login_required(request: Request, _exc: LoginRequired):
    return send_to(request, "/connexion")


@app.middleware("http")
async def headers(request: Request, call_next):
    response = await call_next(request)
    h = response.headers
    h["Content-Security-Policy"] = CSP
    h["X-Content-Type-Options"] = "nosniff"
    h["Referrer-Policy"] = "strict-origin-when-cross-origin"
    h["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if config.SECURE:
        h["Strict-Transport-Security"] = "max-age=31536000"
    if not config.PUBLIC:
        h["X-Robots-Tag"] = "noindex, nofollow"
    if request.url.path.startswith("/static/") and "v=" in request.url.query:
        h["Cache-Control"] = "public, max-age=31536000, immutable"
    return response


def error_text(exc: StarletteHTTPException) -> str:
    """Le message écrit dans la route ; jamais le texte anglais par défaut de Starlette (« Not Found »)."""
    if exc.detail != HTTPStatus(exc.status_code).phrase:
        return str(exc.detail)
    return "Cette page n'existe pas ou plus." if exc.status_code == 404 else "Cette action n'est pas possible."


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, _exc: RequestValidationError):  # /objets/abc, ?page=x : adresse abîmée
    return await http_error(request, HTTPException(404))


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: HTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    if is_htmx(request):  # app.js affiche un toast à partir de ce texte
        return PlainTextResponse(error_text(exc), status_code=exc.status_code)
    return render(request, "erreur.html", status_code=exc.status_code, code=exc.status_code, detail=error_text(exc))


@app.exception_handler(Exception)
async def crash(request: Request, exc: Exception):  # jamais de trace affichée ; elle part dans journald
    import logging

    logging.getLogger("app").exception("Erreur non gérée sur %s", request.url.path)
    if is_htmx(request):
        return PlainTextResponse("Une erreur est survenue.", status_code=500)
    return render(request, "erreur.html", status_code=500, code=500)


@app.get("/healthz")
def healthz():
    """Santé publique : toujours 200 tant que le processus répond."""
    return {"ok": True}


@app.get("/healthz/lb")
def healthz_lb():
    """Santé vue par Caddy : 503 pendant la mise hors trafic (fichier DATA_DIR/drain-PORT)."""
    if Path(config.DATA_DIR, f"drain-{config.PORT}").exists():
        return JSONResponse({"ok": False, "draining": True}, status_code=503)
    return {"ok": True}


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots():
    return "User-agent: *\n" + ("Allow: /\n" if config.PUBLIC else "Disallow: /\n")


@app.get("/manifest.webmanifest")
def manifest():
    icons = [
        {"src": "/static/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "/static/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "/static/icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ]
    data = {
        "name": config.TITLE,
        "short_name": config.TITLE,
        "lang": "fr",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#e8f2f8",
        "theme_color": "#e8f2f8",
        "icons": icons,
    }
    return JSONResponse(data, media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker():
    """Servi à la racine pour couvrir tout le site ; jamais mis en cache."""
    return FileResponse(STATIC / "js/sw.js", media_type="text/javascript", headers={"Cache-Control": "no-cache"})
