from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from starlette.staticfiles import StaticFiles

A_YEAR = "public, max-age=31536000, immutable"
CHECK_FIRST = "no-cache"
SAFETY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    # Nobody may put our pages inside theirs and trick an officer into clicking.
    "Content-Security-Policy": "frame-ancestors 'none'",
    "Permissions-Policy": "camera=(self), geolocation=(self), microphone=()",
}


class BuiltFiles(StaticFiles):
    """Files with a hash in their name never change, so browsers may keep them."""

    async def get_response(self, path: str, scope: dict) -> Response:
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = A_YEAR
        return response


def add_website(app: FastAPI, folder: Path) -> None:
    """Serves the built website beside the API. One address, so cookies need no special care."""
    if not (folder / "index.html").exists():
        return  # during development Vite serves the website
    root = folder.resolve()
    app.mount("/assets", BuiltFiles(directory=root / "assets"))

    @app.get("/{path:path}", include_in_schema=False)
    async def page(path: str, request: Request) -> FileResponse:
        if path.startswith(("api/", "ws")):
            raise HTTPException(404, "Not Found")
        wanted = (root / path).resolve()
        # The check on the parent stops "../" from reaching files outside the website.
        if path and root in wanted.parents and wanted.is_file():
            return FileResponse(wanted, headers={"Cache-Control": "public, max-age=86400"})
        return FileResponse(root / "index.html", headers={"Cache-Control": CHECK_FIRST})
