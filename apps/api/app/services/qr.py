"""Tag numbers and the QR that points at the public page.

The QR encodes a URL on the *web* app, not the API — a buyer scanning an ear
tag at a haat gets a page, not JSON.
"""

from __future__ import annotations

import io

import qrcode
from qrcode.image.svg import SvgPathImage


def build_tag(farm_prefix: str, species_prefix: str, sequence: int) -> str:
    """RDF-CW-0042: the farm's own prefix, the species prefix, a sequence.

    Older tags generated before a farm had its own prefix stay as they were
    (e.g. the prototype's CW-0142) — see routes/animals.py and
    services/tagging.py. Changing farm.tag_prefix later never rewrites them.
    """
    return f"{farm_prefix}-{species_prefix}-{sequence:04d}"


def next_sequence(existing_tags: list[str], farm_prefix: str, species_prefix: str) -> int:
    """Highest number already used for this farm+species combination, plus one.

    Tags from before the farm had a prefix (or from before this scheme
    existed) simply don't match and are ignored — the new scheme starts
    counting fresh rather than trying to graft onto an old numbering.
    """
    prefix = f"{farm_prefix}-{species_prefix}-"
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
