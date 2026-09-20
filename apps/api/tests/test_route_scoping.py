"""Every farm-scoped route must depend on farm membership, or a bug in one
route module could quietly read or write across farms. This walks the whole
registered route table and fails loudly if a route is missing the check —
new routes get this for free without anyone remembering to write a test.
"""

from __future__ import annotations

from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute

from app.api.deps import FARM_SCOPED_MARKER
from app.main import create_app

# Routes that intentionally do not belong to one farm: account-level auth and
# profile (a brand-new account has no farm yet, and /me/farms exists to list
# every farm a user is on), the public buyer page (looked up by tag across
# every farm, with no signed-in caller at all), accepting an invitation
# (the whole point is that the caller isn't a member of this farm yet), and
# the species/breed catalogue (a platform-wide list, not something a farm
# owns — every signed-in user reads the same rows).
NOT_FARM_SCOPED = {
    ("POST", "/api/v1/auth/register"),
    ("POST", "/api/v1/auth/login"),
    ("GET", "/api/v1/auth/me"),
    ("GET", "/api/v1/me"),
    ("PATCH", "/api/v1/me"),
    ("POST", "/api/v1/me/password"),
    ("POST", "/api/v1/me/photo"),
    ("GET", "/api/v1/me/farms"),
    ("POST", "/api/v1/me/farms/{farm_id}/switch"),
    ("POST", "/api/v1/invitations/{token}/accept"),
    ("GET", "/api/v1/public/animals/{tag}"),
    ("GET", "/api/v1/public/animals/{tag}/qr.png"),
    ("GET", "/api/v1/species"),
    ("GET", "/api/v1/species/{species_id}/breeds"),
}


def _dependant_tree(dependant: Dependant):
    yield dependant
    for sub in dependant.dependencies:
        yield from _dependant_tree(sub)


def _is_farm_scoped(route: APIRoute) -> bool:
    return any(
        getattr(dep.call, FARM_SCOPED_MARKER, False) for dep in _dependant_tree(route.dependant)
    )


def test_every_farmer_facing_route_is_farm_scoped():
    app = create_app()
    routes = [
        r
        for r in app.routes
        if isinstance(r, APIRoute) and r.path.startswith("/api/v1/") and "admin" not in r.tags
    ]
    assert routes, "no routes found — the app didn't register as expected"

    unscoped = [
        (method, route.path)
        for route in routes
        for method in route.methods
        if (method, route.path) not in NOT_FARM_SCOPED and not _is_farm_scoped(route)
    ]
    assert not unscoped, (
        f"these routes never resolve a farm membership, so they either leak across "
        f"farms or need adding to NOT_FARM_SCOPED with a reason: {unscoped}"
    )


def test_every_farm_scoped_route_actually_appears():
    """A canary: if _is_farm_scoped ever stops matching anything (e.g. current_member
    gets renamed), every route would silently look "unscoped" and the test above
    would fail loudly — but flip it around too, so a false "all scoped" is caught."""
    app = create_app()
    routes = [r for r in app.routes if isinstance(r, APIRoute) and r.path.startswith("/api/v1/")]
    scoped_count = sum(1 for r in routes if _is_farm_scoped(r))
    assert scoped_count >= 10, "expected most farmer-facing routes to be farm-scoped"
