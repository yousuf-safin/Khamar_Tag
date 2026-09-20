"""Farm tag prefixes: suggested from the farm name, editable, never rewritten.

A tag is `{farm_prefix}-{species_prefix}-{sequence}`, e.g. RDF-CW-0042.
Changing a farm's prefix only affects animals tagged after the change — see
routes/animals.py and services/qr.py.
"""

from __future__ import annotations

import re

MAX_LENGTH = 10


def suggest_tag_prefix(farm_name: str) -> str:
    """Rahima Dairy Farm -> RDF. Trishal Khamar -> TK. Khamar -> KHA."""
    words = re.findall(r"[A-Za-z]+", farm_name)
    if len(words) >= 2:
        prefix = "".join(w[0] for w in words)[:MAX_LENGTH]
    elif words:
        prefix = words[0][:3]
    else:
        prefix = "FARM"
    return prefix.upper() or "FARM"
