"""The buyer page. No auth, and no farm-private number anywhere in it.

Rule 5 is enforced by the response schema in `app/schemas/public.py`, which has
no field for purchase price, feed or medicine cost, margin, or the farmer's
phone number. `tests/test_api_public.py` asserts that stays true.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select

from app.api.deps import SessionDep, TodayDep
from app.api.v1 import loaders, presenters
from app.core.config import settings
from app.core.constants import AnimalStatus
from app.models.animal import Animal
from app.schemas.public import PublicAnimal
from app.services import qr
from app.storage import get_storage

router = APIRouter(prefix="/public", tags=["public"])


@router.get("/animals/{tag}", response_model=PublicAnimal)
async def public_animal(
    tag: str, session: SessionDep, today: TodayDep
) -> PublicAnimal | RedirectResponse:
    animal = await loaders.get_animal_by_tag(session, tag)
    if animal is None:
        # A re-tagged animal's old QR still has to go somewhere.
        current_tag = await loaders.current_tag_for_old_tag(session, tag)
        if current_tag is not None:
            return RedirectResponse(url=f"/api/v1/public/animals/{current_tag}", status_code=301)
        raise HTTPException(status_code=404, detail="No animal with that tag")

    on_record = (
        await session.execute(
            select(func.count(Animal.id)).where(
                Animal.farm_id == animal.farm_id, Animal.status == AnimalStatus.ACTIVE
            )
        )
    ).scalar_one()

    storage = get_storage()
    urls = [storage.url_for(p.storage_path) for p in animal.photos]

    return presenters.public_animal(
        animal,
        animal.farm,
        today,
        animals_on_record=int(on_record),
        photo_urls=urls,
    )


@router.get(
    "/animals/{tag}/qr.png",
    response_class=Response,
    responses={200: {"content": {"image/png": {}}}},
)
async def public_qr(tag: str, session: SessionDep) -> Response:
    """The image printed on the ear tag. Encodes the web page, not this API."""
    animal = await loaders.get_animal_by_tag(session, tag)
    if animal is None:
        raise HTTPException(status_code=404, detail="No animal with that tag")
    png = qr.qr_png(qr.public_url(animal.tag, settings.public_base_url))
    return Response(
        content=png,
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=86400"},
    )
