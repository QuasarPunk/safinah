from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import FileResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app import schemas as s
from app.database import session
from app.models import Attachment, Category, Item, Location
from app.repositories.inventory import get, listing, photos
from app.services.images import file_path, remove, upload
from app.services.inventory import save

router = APIRouter(prefix="/api")
DB = Annotated[Session, Depends(session)]
Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0)]


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/items", response_model=list[s.ItemRead])
def items(
    db: DB,
    limit: Limit = 50,
    offset: Offset = 0,
    name: str | None = None,
    category_id: UUID | None = None,
    location_id: UUID | None = None,
    operational_status: s.Status | None = None,
    condition: s.Condition | None = None,
    available: bool | None = None,
):
    return listing(
        db,
        Item,
        limit,
        offset,
        name=name,
        category_id=category_id,
        location_id=location_id,
        operational_status=operational_status,
        condition=condition,
        available=available,
    )


@router.get("/items/{id}", response_model=s.ItemRead)
def item(id: UUID, db: DB):
    return get(db, Item, id)


@router.post("/items", response_model=s.ItemRead, status_code=201)
def create_item(data: s.ItemCreate, db: DB, response: Response):
    from app.repositories.inventory import possible_matches

    response.headers["X-Possible-Matches"] = str(possible_matches(db, data))
    return save(db, Item, data)


@router.patch("/items/{id}", response_model=s.ItemRead)
def patch_item(id: UUID, data: s.ItemPatch, db: DB):
    from sqlalchemy import text

    db.execute(text("BEGIN IMMEDIATE"))
    row = get(db, Item, id)
    changes = data.model_dump(exclude_unset=True)
    try:
        s.ItemCreate.model_validate(
            {
                field: changes.get(field, getattr(row, field))
                for field in s.ItemCreate.model_fields
            }
        )
    except ValidationError as exc:
        raise HTTPException(422, exc.errors()[0]["msg"]) from exc
    for field, value in changes.items():
        setattr(row, field, value)
    db.commit()
    return row


@router.get("/items/{id}/attachments", response_model=list[s.AttachmentRead])
def attachments(id: UUID, db: DB):
    get(db, Item, id)
    return photos(db, id)


@router.post(
    "/items/{id}/attachments", response_model=s.AttachmentRead, status_code=201
)
def add_photo(
    request: Request,
    id: UUID,
    db: DB,
    file: UploadFile,
    description: str | None = Form(None),
):
    return upload(db, request.app.state.settings, id, file, description)


@router.get("/attachments/{id}/content")
def content(request: Request, id: UUID, db: DB):
    row = get(db, Attachment, id)
    path = file_path(request.app.state.settings, row)
    if not path.is_file():
        raise HTTPException(404, "Archivo ausente")
    return FileResponse(
        path, media_type=row.mime_type, headers={"Cache-Control": "no-store"}
    )


@router.get("/categories", response_model=list[s.CategoryRead])
def categories(db: DB, limit: Limit = 50, offset: Offset = 0):
    return listing(db, Category, limit, offset)


@router.post("/categories", response_model=s.CategoryRead, status_code=201)
def create_category(data: s.CategoryCreate, db: DB):
    return save(db, Category, data)


@router.patch("/categories/{id}", response_model=s.CategoryRead)
def patch_category(id: UUID, data: s.CategoryPatch, db: DB):
    return save(db, Category, data, id)


@router.delete("/categories/{id}", status_code=204)
def delete_category(id: UUID, db: DB, request: Request):
    remove(db, request.app.state.settings, Category, id)
    return Response(status_code=204)


@router.get("/locations", response_model=list[s.LocationRead])
def locations(db: DB, limit: Limit = 50, offset: Offset = 0):
    return listing(db, Location, limit, offset)


@router.post("/locations", response_model=s.LocationRead, status_code=201)
def create_location(data: s.LocationCreate, db: DB):
    return save(db, Location, data)


@router.patch("/locations/{id}", response_model=s.LocationRead)
def patch_location(id: UUID, data: s.LocationPatch, db: DB):
    return save(db, Location, data, id)


@router.delete("/locations/{id}", status_code=204)
def delete_location(id: UUID, db: DB, request: Request):
    remove(db, request.app.state.settings, Location, id)
    return Response(status_code=204)


@router.delete("/items/{id}", status_code=204)
def delete_item(id: UUID, db: DB, request: Request):
    remove(db, request.app.state.settings, Item, id)
    return Response(status_code=204)


@router.delete("/attachments/{id}", status_code=204)
def delete_attachment(id: UUID, db: DB, request: Request):
    remove(db, request.app.state.settings, Attachment, id)
    return Response(status_code=204)
