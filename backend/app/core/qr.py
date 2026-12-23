import io

import qrcode
from fastapi import Request


def our_address(request: Request) -> str:
    """The site address the person is on, but only if it is one of ours."""
    origins = request.app.state.settings.origins
    host = request.headers.get("host", "")
    return next((o for o in origins if o.partition("://")[2] == host), origins[0])


def qr_png(text: str) -> bytes:
    picture = io.BytesIO()
    qrcode.make(text, box_size=14).save(picture, format="PNG")
    return picture.getvalue()
