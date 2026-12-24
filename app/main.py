"""Application : montages, en-têtes de sécurité et de cache, santé, robots, PWA."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import config, db
from app.routes import public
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
app.include_router(public.router)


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


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: HTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    if is_htmx(request):  # app.js affiche un toast à partir de ce texte
        return PlainTextResponse(str(exc.detail), status_code=exc.status_code)
    return render(request, "erreur.html", status_code=exc.status_code, code=exc.status_code)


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
        "background_color": "#fbfbf9",
        "theme_color": "#fbfbf9",
        "icons": icons,
    }
    return JSONResponse(data, media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker():
    """Servi à la racine pour couvrir tout le site ; jamais mis en cache."""
    return FileResponse(STATIC / "js/sw.js", media_type="text/javascript", headers={"Cache-Control": "no-cache"})
