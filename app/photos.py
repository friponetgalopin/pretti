"""Photos des objets : redressées, réduites en WebP, sans métadonnées (un téléphone y écrit sa position GPS)."""

from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps

from app import config


class Unreadable(Exception):
    """Le fichier envoyé n'est pas une image lisible."""


def folder() -> Path:
    return config.DATA_DIR / "uploads"


def save(file) -> str:
    try:
        # exif_transpose avant la réduction : sinon les photos prises en portrait sont couchées
        image = ImageOps.exif_transpose(Image.open(file)).convert("RGB")
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as e:
        raise Unreadable from e
    image.thumbnail((1000, 1000))
    image.info.clear()
    folder().mkdir(parents=True, exist_ok=True)
    name = f"{uuid4().hex}.webp"
    image.save(folder() / name, "WEBP", quality=82)
    return name


def delete(name: str | None) -> None:
    if name:
        (folder() / name).unlink(missing_ok=True)
