import logging
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO

import httpx

from app.config import get_settings
from app.schemas.cv import (
    CandidatePipelineStatus,
    CandidateProfile,
    CandidateResult,
    ModuleScore,
    PipelineStage,
    ScoreSummary,
)
from app.services.category_views import apply_workspace_fields, build_category_views
from app.services.extractor import EXTRACTION_FALLBACK_WARNING, extract_profile
from app.services.pdf_parser import CVInputError, extract_pdf_text
from app.services.score_cache import SCORE_CACHE_TTL_SECONDS, load_cached_score, store_score_cache
from app.services.scoring.graph import run_scoring_graph
from app.services.scoring.modules import SCORING_FALLBACK_NOTE
from app.services.storage import candidate_file, is_valid_candidate_id, read_model, save_pdf, write_model
from app.services.supabase_scores import compute_cv_hash, persist_candidate_score


logger = logging.getLogger("devlens.pipeline")

STAGE_DEFINITIONS = [
    ("cv_upload", "CV Upload", "Waiting for CV upload."),
    ("extraction", "Extraction Agent", "Waiting for extraction agent."),
    ("scoring", "Scoring Agent", "Waiting for scoring agent."),
    ("summarizer", "Summarizer Agent", "Waiting for summarizer agent."),
    ("results_ready", "Results Ready", "Waiting for final results."),
]
INTERRUPTED_MESSAGE = "The server restarted before scoring finished. Please upload the CV again."


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _result_path(candidate_id: str) -> Path:
    return candidate_file(get_settings().storage_dir, candidate_id)


def _status_path(candidate_id: str) -> Path:
    return candidate_file(get_settings().storage_dir / "jobs", candidate_id)


def _default_stages() -> list[PipelineStage]:
    return [
        PipelineStage(key=key, label=label, status="idle", message=message)
        for key, label, message in STAGE_DEFINITIONS
    ]


def _stage_map(status: CandidatePipelineStatus) -> dict[str, PipelineStage]:
    return {stage.key: stage for stage in status.stages}


def save_pipeline_status(status: CandidatePipelineStatus) -> CandidatePipelineStatus:
    status.updated_at = _utc_now()
    write_model(_status_path(status.candidate_id), status)
    return status


def create_pipeline_status(candidate_id: str, target_role: str) -> CandidatePipelineStatus:
    now = _utc_now()
    status = CandidatePipelineStatus(
        candidate_id=candidate_id,
        status="queued",
        target_role=target_role,
        stages=_default_stages(),
        created_at=now,
        updated_at=now,
    )
    return save_pipeline_status(status)


def load_pipeline_status(candidate_id: str) -> CandidatePipelineStatus | None:
    if not is_valid_candidate_id(candidate_id):
        return None
    return read_model(_status_path(candidate_id), CandidatePipelineStatus)


def _ensure_pipeline_status(candidate_id: str, target_role: str) -> CandidatePipelineStatus:
    return load_pipeline_status(candidate_id) or create_pipeline_status(candidate_id, target_role)


def update_stage(
    candidate_id: str,
    stage_key: str,
    stage_status: str,
    message: str,
    *,
    target_role: str | None = None,
) -> CandidatePipelineStatus:
    status = load_pipeline_status(candidate_id)
    if status is None:
        status = create_pipeline_status(candidate_id, target_role or "")
    if target_role and not status.target_role:
        status.target_role = target_role
    status.status = "processing" if stage_status != "error" else "error"
    stages = _stage_map(status)
    stage = stages.get(stage_key)
    if stage is None:
        stage = PipelineStage(key=stage_key, label=stage_key.replace("_", " ").title())
        status.stages.append(stage)

    stage.status = stage_status  # type: ignore[assignment]
    stage.message = message
    if stage_status == "in_progress" and not stage.started_at:
        stage.started_at = _utc_now()
    if stage_status in {"completed", "error"}:
        stage.completed_at = _utc_now()
    if stage_status == "error":
        status.error_message = message
    return save_pipeline_status(status)


def mark_pipeline_complete(candidate_id: str, result: CandidateResult) -> CandidatePipelineStatus:
    status = load_pipeline_status(candidate_id) or create_pipeline_status(candidate_id, result.profile.target_role)
    status.status = "complete"
    status.error_message = None
    status.overall_score = result.summary.overall_score
    status.overall_grade = result.summary.overall_grade
    stages = _stage_map(status)
    for key, label, _ in STAGE_DEFINITIONS:
        stage = stages.get(key)
        if stage is None:
            stage = PipelineStage(key=key, label=label)
            status.stages.append(stage)
            stages[key] = stage
        stage.status = "completed"
        stage.completed_at = stage.completed_at or _utc_now()
    stages["results_ready"].message = "Results are ready for review."
    return save_pipeline_status(status)


def mark_pipeline_error(candidate_id: str, stage_key: str, message: str, *, target_role: str | None = None) -> CandidatePipelineStatus:
    return update_stage(candidate_id, stage_key, "error", message, target_role=target_role)


def status_from_result(result: CandidateResult) -> CandidatePipelineStatus:
    now = _utc_now()
    return CandidatePipelineStatus(
        candidate_id=result.candidate_id,
        status="complete",
        target_role=result.profile.target_role,
        stages=[
            PipelineStage(key=key, label=label, status="completed", message="Completed.", completed_at=now)
            for key, label, _ in STAGE_DEFINITIONS
        ],
        overall_score=result.summary.overall_score,
        overall_grade=result.summary.overall_grade,
        created_at=now,
        updated_at=now,
    )


def process_cv(pdf_path: Path, target_role: str, candidate_id: str | None = None) -> CandidateResult:
    candidate_id = candidate_id or str(uuid.uuid4())
    started = time.perf_counter()
    stage = "extraction"
    _ensure_pipeline_status(candidate_id, target_role)
    logger.info("CV pipeline started candidate_id=%s target_role=%s", candidate_id, target_role)
    try:
        update_stage(candidate_id, "extraction", "in_progress", "Parsing CV text and extracting structured profile.", target_role=target_role)
        logger.info("Extraction started candidate_id=%s", candidate_id)
        raw_text = extract_pdf_text(pdf_path)
        cv_hash = compute_cv_hash(raw_text)
        result = load_cached_score(cv_hash, target_role, candidate_id)
        logger.info(
            "CV score cache %s candidate_id=%s target_role=%s cv_hash=%s",
            "hit" if result else "miss",
            candidate_id,
            target_role,
            cv_hash[:12],
        )
        if result:
            write_model(_result_path(candidate_id), result)
            update_stage(candidate_id, "extraction", "completed", "CV matched a cached score.", target_role=target_role)
            update_stage(candidate_id, "scoring", "completed", "Cached CV score reused.", target_role=target_role)
            update_stage(candidate_id, "summarizer", "completed", "Cached summary reused.", target_role=target_role)
        else:
            profile = _extract_stage(candidate_id, raw_text, target_role)
            stage = "scoring"
            modules, summary = _scoring_stage(candidate_id, profile)
            stage = "summarizer"
            result = _build_result(candidate_id, profile, modules, summary)
            write_model(_result_path(candidate_id), result)
            _cache_score(cv_hash, result)
            _persist_score(result)
        mark_pipeline_complete(candidate_id, result)
        logger.info(
            "CV pipeline completed candidate_id=%s overall_score=%.2f grade=%s duration_seconds=%.2f",
            candidate_id,
            result.summary.overall_score,
            result.summary.overall_grade,
            time.perf_counter() - started,
        )
        return result
    except CVInputError as exc:
        logger.warning("CV rejected candidate_id=%s reason=%s", candidate_id, exc)
        mark_pipeline_error(candidate_id, stage, str(exc), target_role=target_role)
        raise
    except Exception as exc:
        logger.exception("CV pipeline failed candidate_id=%s stage=%s error=%s", candidate_id, stage, type(exc).__name__)
        mark_pipeline_error(candidate_id, stage, f"CV scoring failed during {stage}.", target_role=target_role)
        raise


def _extract_stage(candidate_id: str, raw_text: str, target_role: str) -> CandidateProfile:
    profile = extract_profile(raw_text, target_role)
    logger.info(
        "Extraction completed candidate_id=%s confidence=%s projects=%s skills=%s",
        candidate_id,
        profile.extraction_confidence,
        len(profile.projects),
        len(profile.programming_languages) + len(profile.frameworks_libraries) + len(profile.ml_ai_tools),
    )
    update_stage(candidate_id, "extraction", "completed", "Structured profile extracted from the CV.", target_role=target_role)
    return profile


def _scoring_stage(candidate_id: str, profile: CandidateProfile) -> tuple[list[ModuleScore], ScoreSummary]:
    target_role = profile.target_role
    update_stage(candidate_id, "scoring", "in_progress", "Scoring is running across all categories.", target_role=target_role)
    logger.info("Scoring started candidate_id=%s", candidate_id)
    modules, summary = run_scoring_graph(profile)
    logger.info("Scoring completed candidate_id=%s module_count=%s", candidate_id, len(modules))
    update_stage(candidate_id, "scoring", "completed", "All scoring categories completed in parallel.", target_role=target_role)
    update_stage(candidate_id, "summarizer", "completed", "Final summary generated.", target_role=target_role)
    return modules, summary


def _build_result(
    candidate_id: str,
    profile: CandidateProfile,
    modules: list[ModuleScore],
    summary: ScoreSummary,
) -> CandidateResult:
    return CandidateResult(**apply_workspace_fields(
        candidate_id=candidate_id,
        profile=profile,
        summary=summary,
        modules=modules,
        category_views=build_category_views(profile, modules),
    ))


def _used_llm_fallback(result: CandidateResult) -> bool:
    return EXTRACTION_FALLBACK_WARNING in result.profile.extraction_warnings or any(
        SCORING_FALLBACK_NOTE in module.llm_reasoning for module in result.modules
    )


def _cache_score(cv_hash: str, result: CandidateResult) -> None:
    target_role = result.profile.target_role
    if _used_llm_fallback(result):
        # Caching would keep serving the weaker score for a week after the LLM recovers.
        logger.info("CV score not cached because an LLM fallback was used candidate_id=%s", result.candidate_id)
        return
    if store_score_cache(cv_hash, target_role, result):
        logger.info(
            "CV score cached in Redis candidate_id=%s target_role=%s cv_hash=%s ttl_seconds=%s",
            result.candidate_id,
            target_role,
            cv_hash[:12],
            SCORE_CACHE_TTL_SECONDS,
        )


def _persist_score(result: CandidateResult) -> None:
    try:
        persisted = persist_candidate_score(result)
    except httpx.HTTPStatusError as exc:
        # The exception text and traceback include the request URL, which carries the email.
        logger.warning(
            "CV score Supabase persistence failed candidate_id=%s status_code=%s",
            result.candidate_id,
            exc.response.status_code,
        )
    except Exception:
        logger.warning("CV score Supabase persistence failed candidate_id=%s", result.candidate_id, exc_info=True)
    else:
        if persisted:
            logger.info(
                "CV score persisted to Supabase candidate_id=%s user_id=%s cv_hash=%s",
                result.candidate_id,
                persisted.user_id,
                persisted.cv_hash[:12],
            )


def recover_interrupted_pipelines() -> None:
    """Settle runs that a restart cut off; nothing else would ever finish them.

    Assumes one server process per storage directory, because runs live in its memory.
    """
    for path in (get_settings().storage_dir / "jobs").glob("*.json"):
        try:
            _settle_interrupted_run(path)
        except Exception:
            # One bad file must not keep the server from starting.
            logger.warning("Could not settle interrupted pipeline file=%s", path.name, exc_info=True)


def _settle_interrupted_run(path: Path) -> None:
    status = read_model(path, CandidatePipelineStatus)
    if status is None or status.status not in {"queued", "processing"}:
        return
    candidate_id = path.stem
    result = load_result(candidate_id)
    if result:
        mark_pipeline_complete(candidate_id, result)
        return
    unfinished = next((stage.key for stage in status.stages if stage.status != "completed"), "results_ready")
    mark_pipeline_error(candidate_id, unfinished, INTERRUPTED_MESSAGE)
    logger.warning("Marked interrupted pipeline as failed candidate_id=%s stage=%s", candidate_id, unfinished)


def save_upload(fileobj: BinaryIO) -> Path:
    path = save_pdf(fileobj, get_settings().storage_dir / "uploads")
    logger.info("CV upload saved upload_file=%s", path.name)
    return path


def load_result(candidate_id: str) -> CandidateResult | None:
    if not is_valid_candidate_id(candidate_id):
        return None
    result = read_model(_result_path(candidate_id), CandidateResult)
    if result is None:
        return None
    if not result.category_views:
        result.category_views = build_category_views(result.profile, result.modules)
    if not result.categories or result.total_score is None or result.role_fit_score is None:
        result = CandidateResult(**apply_workspace_fields(
            candidate_id=result.candidate_id,
            profile=result.profile,
            summary=result.summary,
            modules=result.modules,
            category_views=result.category_views,
        ))
    return result
