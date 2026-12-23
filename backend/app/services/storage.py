"""JSON and upload files under the storage directory."""

import json
import logging
import os
import re
import threading
import uuid
from pathlib import Path
from typing import BinaryIO, TypeVar

from pydantic import BaseModel

from app.services.pdf_parser import CVInputError


logger = logging.getLogger("devlens.storage")

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
_COPY_CHUNK_BYTES = 1024 * 1024
_CANDIDATE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")

T = TypeVar("T", bound=BaseModel)

# Status files are polled while the pipeline rewrites them, and Windows refuses to
# replace a file that is open for reading.
_file_lock = threading.Lock()


class UploadTooLargeError(CVInputError):
    pass


def is_valid_candidate_id(candidate_id: str) -> bool:
    return _CANDIDATE_ID.fullmatch(candidate_id) is not None


def candidate_file(directory: Path, candidate_id: str) -> Path:
    if not is_valid_candidate_id(candidate_id):
        raise ValueError("Invalid candidate id")
    return directory / f"{candidate_id}.json"


def write_model(path: Path, model: BaseModel) -> None:
    """Write through a temp file so a reader or a crash never sees a partial document."""
    payload = model.model_dump_json(indent=2)
    temp_path = path.with_name(f"{path.name}.tmp")
    with _file_lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path.write_text(payload, encoding="utf-8")
        os.replace(temp_path, path)


def read_model(path: Path, model: type[T]) -> T | None:
    try:
        with _file_lock:
            payload = path.read_text(encoding="utf-8")
        return model.model_validate(json.loads(payload))
    except FileNotFoundError:
        return None
    except ValueError as exc:
        # Not logging the message: pydantic errors quote the CV content.
        logger.error("Stored file is unreadable file=%s error=%s", path.name, type(exc).__name__)
        return None


def save_pdf(fileobj: BinaryIO, directory: Path) -> Path:
    header = fileobj.read(1024)
    if b"%PDF-" not in header:
        raise CVInputError("This file is not a valid PDF.")

    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{uuid.uuid4()}.pdf"
    written = len(header)
    try:
        with path.open("wb") as out:
            out.write(header)
            while chunk := fileobj.read(_COPY_CHUNK_BYTES):
                written += len(chunk)
                if written > MAX_UPLOAD_BYTES:
                    raise UploadTooLargeError(f"The PDF is larger than the {MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit.")
                out.write(chunk)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path
