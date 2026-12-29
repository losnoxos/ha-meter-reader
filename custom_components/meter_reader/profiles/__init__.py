"""Register optical readers here. Each reader accepts a decoded RGB image."""

from dataclasses import dataclass
from io import BytesIO

import numpy as np
from PIL import Image, UnidentifiedImageError

from . import m100

PROFILES = {"heitland_m100": m100}


@dataclass(frozen=True)
class Reading:
    litres: int | None = None
    exact: str | None = None
    reason: str = "invalid_image"
    overlay: bytes | None = None


def analyze(raw: bytes, profile: str, *, calibration=None) -> Reading:
    """Process in the executor using only the supplied frame and packaged data."""
    try:
        with Image.open(BytesIO(raw), formats=("JPEG",)) as source:
            if source.size != (640, 480):
                return Reading(reason="wrong_size")
            if not raw.endswith(b"\xff\xd9"):
                return Reading()
            image = source.convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        return Reading()
    if np.median(np.asarray(image.convert("L"))) < 40:
        return Reading(reason="dark")
    try:
        reader = PROFILES[profile].read
        litres, exact, reason, overlay = (
            reader(image)
            if calibration is None
            else reader(image, calibration=calibration)
        )
    except (ValueError, np.linalg.LinAlgError):
        return Reading(reason="no_geometry")
    out = BytesIO()
    if overlay is not None:
        overlay.save(out, "PNG")
    return Reading(litres, exact, reason, out.getvalue() or None)
