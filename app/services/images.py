import re
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi import HTTPException
from PIL import Image, ImageOps
from sqlalchemy import text

from app.models import Attachment, Item
from app.repositories.inventory import get, photos


def file_path(settings, row):
    name = row.relative_path
    if (
        not re.fullmatch(r"[0-9a-f]{32}\.(jpeg|webp|png)", name)
        or name != row.stored_filename
        or row.mime_type != "image/" + name.split(".")[-1]
    ):
        raise HTTPException(500, "Ruta inválida")
    path = settings.uploads / name
    if path.is_symlink():
        raise HTTPException(500, "Enlace inválido")
    return path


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
            output = BytesIO()
            clean.save(output, format=fmt, quality=92)
            return fmt.lower(), output.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise HTTPException(415, "Foto corrupta o formato no admitido") from exc


def upload(db, settings, key, file, description):
    fmt, content = sanitize(settings, file)
    db.execute(text("BEGIN IMMEDIATE"))
    get(db, Item, key)
    name = f"{uuid4().hex}.{fmt}"
    row = Attachment(
        item_id=key,
        original_filename=Path((file.filename or "foto").replace(chr(92), "/")).name[
            :255
        ],
        stored_filename=name,
        relative_path=name,
        mime_type="image/" + fmt,
        size_bytes=len(content),
        description=description,
    )
    settings.uploads.mkdir(parents=True, exist_ok=True)
    path = file_path(settings, row)
    stream = path.open("xb")
    try:
        with stream:
            stream.write(content)
        db.add(row)
        db.commit()
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise
    return row


def remove(db, settings, model, key):
    db.execute(text("BEGIN IMMEDIATE"))
    row = get(db, model, key)
    files = photos(db, key) if model is Item else [row] if model is Attachment else []
    db.delete(row)
    db.flush()
    if not files:
        db.commit()
        return
    # Stage renames on the same volume. Preserve staged files if recovery fails.

    with TemporaryDirectory(dir=settings.uploads, delete=False) as folder:
        removed = []
        try:
            for photo in files:
                path = file_path(settings, photo)
                backup = Path(folder) / path.name
                path.replace(backup)
                removed.append((backup, path))
            db.commit()
        except Exception:
            db.rollback()
            for backup, path in removed:
                try:
                    backup.replace(path)
                except OSError:
                    continue
            raise
        else:
            for backup, _ in removed:
                backup.unlink(missing_ok=True)
        finally:
            try:
                Path(folder).rmdir()
            except OSError:
                pass


def inspect_photos(db, settings):
    from sqlalchemy import select

    issues = []
    known = set()
    db.execute(text("BEGIN IMMEDIATE"))
    try:
        for row in db.scalars(select(Attachment)):
            known.add(row.relative_path)
            try:
                path = file_path(settings, row)
            except HTTPException:
                issues.append(("Referencia inválida", row.id))
                continue
            if not path.is_file():
                issues.append(("Ausente", row.id))
                continue
            try:
                if path.stat().st_size != row.size_bytes:
                    raise ValueError
                with Image.open(path, formats=["JPEG", "PNG", "WEBP"]) as image:
                    if (
                        image.format.lower() != path.suffix[1:]
                        or image.width * image.height > settings.max_pixels
                    ):
                        raise ValueError
                    image.verify()
                with Image.open(path) as image:
                    image.load()
            except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
                issues.append(("Corrupta", row.id))
        if settings.uploads.exists():
            for path in settings.uploads.iterdir():
                if path.name not in known:
                    issues.append(("Sin referencia", repr(path.name)))
        return issues
    finally:
        db.rollback()
