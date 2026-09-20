"""One photo a month. Multipart in, a URL out."""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.api.deps import FarmDep, RequirePhotoUpload, SessionDep, TodayDep
from app.api.v1 import loaders
from app.models.photo import Photo
from app.schemas.entries import PhotoOut
from app.storage import get_storage

router = APIRouter(prefix="/animals/{animal_id}/photos", tags=["photos"])

ALLOWED = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_BYTES = 8 * 1024 * 1024


def _out(photo: Photo) -> PhotoOut:
    return PhotoOut(
        id=photo.id,
        created_at=photo.created_at,
        updated_at=photo.updated_at,
        animal_id=photo.animal_id,
        taken_on=photo.taken_on,
        month_key=photo.month_key,
        url=get_storage().url_for(photo.storage_path),
        is_cover=photo.is_cover,
    )


@router.get("", response_model=list[PhotoOut])
async def list_photos(animal_id: uuid.UUID, session: SessionDep, farm: FarmDep) -> list[PhotoOut]:
    animal = await loaders.get_animal(session, farm, animal_id)
    return [_out(p) for p in animal.photos]


@router.post("", response_model=PhotoOut, status_code=status.HTTP_201_CREATED)
async def upload_photo(
    animal_id: uuid.UUID,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    _: RequirePhotoUpload,
    file: UploadFile = File(...),
    taken_on: date | None = Form(default=None),
    is_cover: bool = Form(default=False),
) -> PhotoOut:
    animal = await loaders.get_animal(session, farm, animal_id)

    suffix = ALLOWED.get(file.content_type or "")
    if suffix is None:
        raise HTTPException(status_code=415, detail="Send a JPEG, PNG or WebP image")

    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="Image is larger than 8 MB")

    on = taken_on or today
    photo_id = uuid.uuid4()
    key = f"animals/{animal.id}/{photo_id}{suffix}"
    stored = await get_storage().save(key=key, data=data, content_type=file.content_type or "")

    photo = Photo(
        id=photo_id,
        animal_id=animal.id,
        taken_on=on,
        month_key=on.strftime("%Y-%m"),
        storage_path=stored.path,
        is_cover=is_cover,
    )
    if is_cover:
        for existing in animal.photos:
            existing.is_cover = False
    session.add(photo)
    await session.flush()
    return _out(photo)
