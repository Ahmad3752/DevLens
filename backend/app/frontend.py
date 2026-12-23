from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


def register_frontend(app: FastAPI, dist: Path) -> None:
    """Serve the built single-page app, falling back to index.html for unknown paths."""
    index = dist / "index.html"
    if not index.exists():
        return

    assets = dist / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    # The request path is only ever a key into this mapping. Joining it onto dist
    # would let "../" or an absolute path read any file on the server.
    public_files = {path.relative_to(dist).as_posix(): path for path in dist.rglob("*") if path.is_file()}

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        path = public_files.get(full_path)
        # A rebuild while the server runs can remove a file from the list above.
        return FileResponse(path if path and path.is_file() else index)
