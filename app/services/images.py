import re
from io import BytesIO
from uuid import uuid4

from fastapi import HTTPException
from PIL import Image, ImageOps

from app.models import Attachment, Category, Item, Location
from app.repositories.inventory import get, photos


def sanitize(settings, file):
    raw = file.file.read(settings.max_bytes + 1)
    if len(raw) > settings.max_bytes:
        raise HTTPException(413, "Foto demasiado grande")
    try:
        with Image.open(BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as image:
            fmt = image.format
            if (
                max(image.size) > settings.max_side
                or image.width * image.height > settings.max_pixels
                or getattr(image, "is_animated", False)
            ):
                raise HTTPException(413, "Dimensiones excesivas o imagen animada")
            image.verify()
        with Image.open(BytesIO(raw)) as image:
            clean = ImageOps.exif_transpose(image).convert(
                "RGB" if fmt == "JPEG" else "RGBA"
            )
            clean.info.clear()

            clean.thumbnail((2400, 2400))
            for quality in (90, 82, 74, 68):
                output = BytesIO()
                clean.save(output, format="WEBP", quality=quality)
                if output.tell() <= settings.target_bytes:
                    break
            return output.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(415, "Foto corrupta o formato no admitido") from None


def path(row):
    if (
        not re.fullmatch(r"[a-f0-9]{32}\.webp", row.stored_filename)
        or row.relative_path
        != f"{row.workspace_id}/{row.item_id}/{row.stored_filename}"
    ):
        raise HTTPException(500, "Referencia inválida")
    return row.relative_path


def download(state, row):
    return state.provider.storage("GET", path(row))


def upload(db, state, key, file, description):
    get(db, Item, key)
    if len(photos(db, key)) >= state.settings.max_photos:
        raise HTTPException(409, "Límite de fotos alcanzado")
    content = sanitize(state.settings, file)
    name = uuid4().hex + ".webp"
    row = Attachment(
        item_id=key,
        original_filename="foto.webp",
        stored_filename=name,
        relative_path=f"{db.info['space']}/{key}/{name}",
        mime_type="image/webp",
        size_bytes=len(content),
        description=description,
    )
    db.add(row)
    db.flush()
    location = path(row)
    state.provider.storage("POST", location, content=content)
    try:
        db.commit()
    except Exception:
        db.rollback()
        state.provider.storage("DELETE", location)
        raise
    return row


def remove(db, state, model, key):
    row = get(db, model, key)
    if model not in (Attachment, Category, Location):
        raise HTTPException(405)
    if model is Attachment:
        location = path(row)
        content = download(state, row)
    db.delete(row)
    db.flush()
    if model is Attachment:
        state.provider.storage("DELETE", location)
        try:
            db.commit()
        except Exception:
            db.rollback()
            state.provider.storage("POST", location, content=content)
            raise


def inspect_photos(db, state):
    from sqlalchemy import select

    issues = []
    for row in db.scalars(select(Attachment)):
        try:
            raw = download(state, row)
            with Image.open(BytesIO(raw), formats=["WEBP"]) as image:
                if len(raw) != row.size_bytes:
                    raise ValueError
                image.load()
        except HTTPException as exc:
            issues.append((exc.detail, row.id))
        except (ValueError, OSError, Image.DecompressionBombError):
            issues.append(("Corrupta", row.id))
    return issues
