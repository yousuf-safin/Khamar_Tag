"""Tag numbers and the QR that points at the public page.

The QR encodes a URL on the *web* app, not the API — a buyer scanning an ear
tag at a haat gets a page, not JSON.
"""

from __future__ import annotations

import io

import qrcode
from qrcode.image.svg import SvgPathImage

from app.core.constants import TAG_PREFIX, Species


def build_tag(species: Species, sequence: int) -> str:
    """CW-0142, GT-0027, HN-0310 — the prototype's format, kept verbatim."""
    return f"{TAG_PREFIX[Species(species)]}-{sequence:04d}"


def next_sequence(existing_tags: list[str], species: Species) -> int:
    """Highest number already used for this species on this farm, plus one."""
    prefix = TAG_PREFIX[Species(species)] + "-"
    used = []
    for tag in existing_tags:
        if tag.startswith(prefix):
            suffix = tag[len(prefix) :]
            if suffix.isdigit():
                used.append(int(suffix))
    return (max(used) + 1) if used else 1


def public_url(tag: str, base_url: str) -> str:
    return f"{base_url.rstrip('/')}/a/{tag}"


def qr_svg(payload: str) -> str:
    """Inline-able SVG. Small enough to put straight in a response body."""
    img = qrcode.make(payload, image_factory=SvgPathImage, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode("utf-8")


def qr_png(payload: str, box_size: int = 10, border: int = 2) -> bytes:
    """For printing an ear tag."""
    qr = qrcode.QRCode(box_size=box_size, border=border, error_correction=qrcode.ERROR_CORRECT_M)
    qr.add_data(payload)
    qr.make(fit=True)
    buf = io.BytesIO()
    qr.make_image(fill_color="#14261C", back_color="white").save(buf, format="PNG")
    return buf.getvalue()
