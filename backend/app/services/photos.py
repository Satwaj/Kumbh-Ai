import io
import warnings

import numpy as np
from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 40_000_000
MAX_SIDE = 1024


def safe_photo(data: bytes) -> tuple[bytes, np.ndarray]:
    """A clean JPEG and its pixels. Drawing it again removes the hidden place and time."""
    if len(data) > MAX_BYTES:
        raise HTTPException(422, "This photo is larger than 5 MB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            photo = Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"])
            if photo.width * photo.height > MAX_PIXELS:
                raise HTTPException(422, "This photo has too many pixels.")
            photo = ImageOps.exif_transpose(photo).convert("RGB")
    except (
        UnidentifiedImageError, OSError, ValueError, SyntaxError,
        Image.DecompressionBombError, Image.DecompressionBombWarning,
    ):  # fmt: skip
        raise HTTPException(422, "Please send a JPEG, PNG or WebP photo.") from None
    photo.thumbnail((MAX_SIDE, MAX_SIDE))
    clean = Image.fromarray(np.asarray(photo))
    out = io.BytesIO()
    clean.save(out, format="JPEG", quality=88)
    return out.getvalue(), np.asarray(clean)[:, :, ::-1].copy()  # OpenCV wants blue first
