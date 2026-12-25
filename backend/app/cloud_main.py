"""Serve the built website alongside the existing API in a cloud deployment."""

from pathlib import Path

from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from app.main import app


class WebsiteFiles(StaticFiles):
    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except HTTPException as exc:
            if (
                exc.status_code == 404
                and not path.startswith(("api/", "health"))
                and not Path(path).suffix
            ):
                return await super().get_response("index.html", scope)
            raise


# The API's root response remains available in the local API entry point.
app.router.routes[:] = [route for route in app.router.routes if getattr(route, "path", None) != "/"]
app.mount("/", WebsiteFiles(directory=Path(__file__).resolve().parents[1] / "web", html=True), name="website")
