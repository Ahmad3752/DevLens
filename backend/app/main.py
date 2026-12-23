from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.frontend import register_frontend
from app.logging_config import setup_logging
from app.middleware import BodySizeLimitMiddleware, log_requests
from app.routers.candidates import router as candidates_router
from app.routers.jobs import router as jobs_router
from app.services.llm_client import provider_status
from app.services.pipeline import recover_interrupted_pipelines
from app.services.storage import MAX_UPLOAD_BYTES


FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

settings = get_settings()
setup_logging(settings.log_level, settings.log_json)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    recover_interrupted_pipelines()
    yield


app = FastAPI(title="DevLens API", version="0.1.0", lifespan=lifespan)

# Allow some room for the multipart framing around the file itself.
app.add_middleware(BodySizeLimitMiddleware, max_bytes=MAX_UPLOAD_BYTES + 64 * 1024)
# The API uses no cookies, so credentials stay off: with a wildcard origin they
# would let any website make authenticated calls if a session is ever added.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.middleware("http")(log_requests)

app.include_router(candidates_router)
app.include_router(jobs_router)


# Async so it keeps answering while CV processing occupies the worker threads.
@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/debug/llm")
def llm_debug():
    return provider_status()


register_frontend(app, FRONTEND_DIST)
