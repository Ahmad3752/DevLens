import re
import time
import uuid

from fastapi import HTTPException
from loguru import logger


_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")


class BodySizeLimitMiddleware:
    """Stop reading a request body once it exceeds the limit.

    Uploads are spooled to disk before the route runs, so the route itself cannot
    prevent an oversized one from filling the disk. FastAPI's own max_body_size
    answers in plain text, whereas clients here expect the usual JSON detail.
    """

    def __init__(self, app, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > self.max_bytes:
                raise HTTPException(status_code=413, detail="The uploaded file is too large.")
            return message

        await self.app(scope, limited_receive, send)


async def log_requests(request, call_next):
    request_id = request.headers.get("x-request-id", "")
    if not _REQUEST_ID.fullmatch(request_id):
        request_id = str(uuid.uuid4())
    start = time.perf_counter()
    bound_logger = logger.bind(request_id=request_id)
    bound_logger.info(
        "request started method={} path={} client={}",
        request.method,
        request.url.path,
        request.client.host if request.client else "unknown",
    )
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = (time.perf_counter() - start) * 1000
        bound_logger.exception(
            "request failed method={} path={} duration_ms={:.2f}",
            request.method,
            request.url.path,
            duration_ms,
        )
        raise

    duration_ms = (time.perf_counter() - start) * 1000
    response.headers["x-request-id"] = request_id
    bound_logger.info(
        "request completed method={} path={} status_code={} duration_ms={:.2f}",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response
