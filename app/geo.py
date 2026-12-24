"""Adresse approximative → rue, ville et coordonnées arrondies, via le géocodage public de l'IGN (sans clé).

Seul appel vers l'extérieur de l'application : le texte de l'adresse, sans numéro, part vers data.geopf.fr."""

import json
import logging
import math
import re
import urllib.error
import urllib.parse
import urllib.request

log = logging.getLogger(__name__)
URL = "https://data.geopf.fr/geocodage/search"
NUMBER = re.compile(r"^\s*\d{1,4}\s*(bis|ter|quater|[a-d])?\b[\s,]*", re.IGNORECASE)  # 5 chiffres = code postal, gardé


class Unavailable(Exception):
    """Le service ne répond pas : l'adresse est gardée telle quelle, sans distance."""


def without_number(address: str) -> str:
    return " ".join(NUMBER.sub("", address).split())


def _fetch(params: dict) -> dict:
    with urllib.request.urlopen(f"{URL}?{urllib.parse.urlencode(params)}", timeout=3) as r:
        return json.load(r)


def _place(feature: dict) -> dict:
    p = feature["properties"]
    lon, lat = feature["geometry"]["coordinates"]
    street = p.get("street") or p.get("name") or ""
    town = f"{p.get('postcode', '')} {p.get('city', '')}".strip()
    label = town if p.get("type") == "municipality" or not street else f"{street}, {town}"
    return {"label": label, "lat": round(lat, 3), "lon": round(lon, 3)}  # 3 décimales ≈ 100 m


def search(address: str) -> list[dict]:
    """Jusqu'à 5 lieux {label, lat, lon}, le plus probable d'abord."""
    query = without_number(address)
    if len(query) < 3:  # refusé par le service
        return []
    try:
        places = [_place(f) for f in _fetch({"q": query[:200], "limit": 5, "autocomplete": 1})["features"]]
    except urllib.error.HTTPError as e:
        if e.code == 400:  # texte que le service refuse (« ((( ») : une adresse introuvable, pas une panne
            return []
        raise Unavailable from e
    except (OSError, ValueError, KeyError, TypeError) as e:
        log.warning("Géocodage indisponible : %s", e.__class__.__name__)
        raise Unavailable from e
    return list({p["label"]: p for p in reversed(places)}.values())[::-1]  # sans doublon, ordre gardé


def distance_m(a, b) -> float | None:
    """Mètres entre deux lieux (approximation plane) ; None si l'un n'est pas localisé."""
    if None in (a["lat"], a["lon"], b["lat"], b["lon"]):
        return None
    dx = (a["lon"] - b["lon"]) * math.cos(math.radians(a["lat"]))
    return 111_320 * math.hypot(a["lat"] - b["lat"], dx)


def distance_fr(meters: float) -> str:
    if meters < 150:
        return "tout près"
    if meters < 950:
        return f"à {round(meters / 100) * 100} m"
    km = meters / 1000
    return f"à {km:.1f} km".replace(".", ",").replace(",0", "") if km < 10 else f"à {km:.0f} km"
