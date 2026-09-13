"""Everything the app exposes under /api/v1.

Route modules are added here phase by phase; the router itself is mounted once
in main.py so there is a single place to see the whole surface.
"""

from fastapi import APIRouter

api_router = APIRouter()

# Routes land here in phase 4: auth, animals, weights, feed, production,
# health, breeding, photos, listings, reports, public.
