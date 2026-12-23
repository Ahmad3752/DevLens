import json
import logging
import re
from typing import Any, Callable, TypeVar

from pydantic import BaseModel, ValidationError

from app.config import get_settings


JSON_SYSTEM = (
    "You are an expert developer CV evaluator. Return only valid JSON. "
    "Do not include markdown, prose, or code fences outside the JSON object."
)

# The OpenAI client otherwise waits up to 10 minutes per attempt.
REQUEST_TIMEOUT_SECONDS = 90

R = TypeVar("R")
T = TypeVar("T", bound=BaseModel)
Provider = tuple[str, Callable[[], Any]]

logger = logging.getLogger("devlens.llm")


def _extract_json(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text).strip()
        text = re.sub(r"```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.S)
        if not match:
            raise
        return json.loads(match.group(0))


def _safe_error(exc: Exception) -> str:
    # Parsing and validation errors quote the model output, which contains CV content.
    if isinstance(exc, ValidationError):
        fields = sorted({".".join(str(part) for part in error["loc"]) for error in exc.errors(include_input=False)})
        return f"{type(exc).__name__}: {exc.error_count()} invalid field(s): {', '.join(fields)[:140]}"
    if isinstance(exc, ValueError):
        return type(exc).__name__
    message = re.sub(r"\s+", " ", str(exc)).strip()
    if len(message) > 180:
        message = f"{message[:177]}..."
    return f"{type(exc).__name__}: {message}"


def _openrouter_llm():
    settings = get_settings()
    if not settings.openrouter_key:
        return None
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=settings.openrouter_model,
        api_key=settings.openrouter_key,
        base_url=settings.openrouter_api_base,
        temperature=0.15,
        max_tokens=4096,
        timeout=REQUEST_TIMEOUT_SECONDS,
        max_retries=2,
        default_headers={
            "HTTP-Referer": "http://127.0.0.1:5173",
            "X-Title": "DevLens",
        },
    )


def _bedrock_llm():
    settings = get_settings()
    from botocore.config import Config
    from langchain_aws import ChatBedrockConverse

    return ChatBedrockConverse(
        model_id=settings.bedrock_model_id,
        region_name=settings.aws_region,
        temperature=0.15,
        max_tokens=4096,
        config=Config(
            connect_timeout=5,
            read_timeout=REQUEST_TIMEOUT_SECONDS,
            retries={"mode": "standard", "max_attempts": 3},
        ),
    )


def _openrouter_first() -> tuple[Provider, ...]:
    return (("openrouter", _openrouter_llm), ("bedrock", _bedrock_llm))


def _bedrock_first() -> tuple[Provider, ...]:
    return (("bedrock", _bedrock_llm), ("openrouter", _openrouter_llm))


def _first_success(providers: tuple[Provider, ...], call: Callable[[Any], R], mode: str) -> R:
    errors: list[str] = []
    for provider, factory in providers:
        try:
            logger.info("LLM provider attempt provider=%s mode=%s", provider, mode)
            llm = factory()
            if llm is None:
                logger.info("LLM provider skipped provider=%s reason=not_configured", provider)
                continue
            result = call(llm)
            logger.info("LLM provider success provider=%s mode=%s", provider, mode)
            return result
        except Exception as exc:
            safe = _safe_error(exc)
            logger.warning("LLM provider failed provider=%s mode=%s error=%s", provider, mode, safe)
            errors.append(f"{provider}: {safe}")
    raise RuntimeError("; ".join(errors) or "No LLM provider configured")


def _invoke_model(prompt: str, model: type[T], system: str, providers: tuple[Provider, ...]) -> T:
    def call(llm: Any) -> T:
        response = llm.with_structured_output(model).invoke([("system", system), ("user", prompt)])
        return response if isinstance(response, model) else model.model_validate(response)

    return _first_success(providers, call, "structured")


def invoke_model_openrouter_first(prompt: str, model: type[T], system: str = JSON_SYSTEM) -> T:
    return _invoke_model(prompt, model, system, _openrouter_first())


def invoke_model_bedrock_first(prompt: str, model: type[T], system: str = JSON_SYSTEM) -> T:
    return _invoke_model(prompt, model, system, _bedrock_first())


def invoke_json(prompt: str, system: str = JSON_SYSTEM) -> dict[str, Any]:
    def call(llm: Any) -> dict[str, Any]:
        return _extract_json(str(llm.invoke([("system", system), ("user", prompt)]).content))

    return _first_success(_openrouter_first(), call, "json")


def provider_status() -> dict[str, Any]:
    settings = get_settings()
    return {
        "openrouter": {
            "configured": bool(settings.openrouter_key),
            "model": settings.openrouter_model,
            "base_url": settings.openrouter_api_base,
        },
        "bedrock": {
            "configured": bool(settings.bedrock_model_id),
            "model": settings.bedrock_model_id,
            "region": settings.aws_region,
        },
    }
