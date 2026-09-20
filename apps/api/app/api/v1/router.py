"""Everything the app exposes under /api/v1.

The router is mounted once in main.py so there is a single place to read the
whole surface. Order matters only for `public`, which must stay unauthenticated.
"""

from fastapi import APIRouter

from app.api.v1.routes import (
    animals,
    auth,
    breeding,
    farm_members,
    farm_settings,
    feed,
    health,
    invitations,
    listings,
    me,
    photos,
    production,
    public,
    reports,
    species,
    weights,
)

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(me.router)
api_router.include_router(animals.router)
api_router.include_router(weights.router)
api_router.include_router(feed.router)
api_router.include_router(production.router)
api_router.include_router(health.router)
api_router.include_router(breeding.router)
api_router.include_router(photos.router)
api_router.include_router(listings.router)
api_router.include_router(reports.router)
api_router.include_router(farm_members.router)
api_router.include_router(farm_settings.router)
api_router.include_router(invitations.router)
api_router.include_router(species.router)
api_router.include_router(public.router)
