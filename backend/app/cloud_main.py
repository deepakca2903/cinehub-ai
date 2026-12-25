"""Serve the built website alongside the existing API in a cloud deployment."""

from pathlib import Path

from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.responses import FileResponse
from starlette.routing import Route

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


website_dir = Path(__file__).resolve().parents[1] / "web"


async def website_home(_request):
    return FileResponse(website_dir / "index.html")


# The included API router can also define /. Put the website first in the
# cloud entry point while keeping the local API entry point unchanged.
app.router.routes.insert(0, Route("/", website_home, methods=["GET", "HEAD"]))
app.mount("/", WebsiteFiles(directory=website_dir, html=True), name="website")
