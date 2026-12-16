import asyncio
import logging
import time
from typing import Any

import httpx
from gradio_client import Client

from app.config.settings import HF_REQUEST_TIMEOUT_SECONDS, HF_SPACE_ID, HF_SPACE_TOKEN


logger = logging.getLogger("nyb.chat.model")
API_NAME = "/generate_answer"


class ModelUnavailableError(RuntimeError):
    pass


def _format_context(context: list[dict], history: list[dict]) -> str:
    sections = []
    recent_history = history[-6:]
    if recent_history:
        history_text = "\n".join(
            f"{message.get('role', 'user')}: {message.get('content', '')}"
            for message in recent_history
        )
        sections.append(
            "Recent conversation (for follow-up context, not a source of company facts):\n"
            f"{history_text}"
        )

    website_context = "\n\n".join(
        (
            f"Source: {item['chunk']['page_title']} ({item['chunk']['page_url']})\n"
            f"{item['chunk']['text']}"
        )
        for item in context
    )
    sections.append(
        "Retrieved website context:\n"
        f"{website_context or 'No relevant website context was retrieved.'}"
    )
    return "\n\n".join(sections)


def _predict_answer(question: str, context: str) -> Any:
    started_at = time.perf_counter()
    logger.info(
        "Initializing Hugging Face Gradio client",
        extra={"space_id": HF_SPACE_ID, "api_name": API_NAME},
    )
    try:
        client = Client(
            HF_SPACE_ID,
            hf_token=HF_SPACE_TOKEN or None,
            verbose=False,
            httpx_kwargs={"timeout": HF_REQUEST_TIMEOUT_SECONDS},
        )
    except Exception as exc:
        _log_gradio_failure(exc, "client_initialization", time.perf_counter() - started_at)
        raise

    logger.info(
        "Hugging Face Gradio client initialized",
        extra={
            "space_id": HF_SPACE_ID,
            "api_name": API_NAME,
            "duration_ms": round((time.perf_counter() - started_at) * 1000),
        },
    )
    prediction_started_at = time.perf_counter()
    logger.info(
        "Starting Hugging Face Gradio inference",
        extra={"space_id": HF_SPACE_ID, "api_name": API_NAME},
    )
    try:
        result = client.predict(
            question=question,
            context=context,
            api_name=API_NAME,
        )
    except Exception as exc:
        _log_gradio_failure(exc, "inference", time.perf_counter() - prediction_started_at)
        raise

    logger.info(
        "Hugging Face Gradio inference completed",
        extra={
            "space_id": HF_SPACE_ID,
            "api_name": API_NAME,
            "duration_ms": round((time.perf_counter() - prediction_started_at) * 1000),
            "response_type": type(result).__name__,
        },
    )
    return result


def _failure_kind(exc: Exception) -> str:
    if isinstance(exc, (TimeoutError, httpx.TimeoutException)):
        return "timeout"

    message = str(exc).casefold()
    if "zerogpu" in message and ("limit" in message or "quota" in message):
        return "zerogpu_quota_exceeded"
    if isinstance(exc, (httpx.NetworkError, ConnectionError, OSError)):
        return "connection_error"

    status_code = _http_status_code(exc)
    if status_code is not None:
        return "upstream_http_error"
    return "inference_error"


def _http_status_code(exc: Exception) -> int | None:
    response = getattr(exc, "response", None)
    status_code = getattr(response, "status_code", None)
    if status_code is None:
        status_code = getattr(exc, "status_code", None)
    return status_code if isinstance(status_code, int) else None


def _log_gradio_failure(exc: Exception, stage: str, duration: float) -> None:
    logger.error(
        "Hugging Face Gradio request failed",
        extra={
            "space_id": HF_SPACE_ID,
            "api_name": API_NAME,
            "stage": stage,
            "failure_kind": _failure_kind(exc),
            "exception_class": type(exc).__name__,
            "http_status_code": _http_status_code(exc),
            "duration_ms": round(duration * 1000),
        },
    )


def _extract_answer(result: Any) -> str:
    if isinstance(result, dict):
        answer = result.get("answer")
    elif isinstance(result, (list, tuple)) and len(result) == 1:
        answer = result[0]
    else:
        answer = result

    if not isinstance(answer, str):
        logger.error(
            "Hugging Face Gradio returned an unexpected response format",
            extra={"response_type": type(result).__name__},
        )
        raise ModelUnavailableError("The AI model returned an invalid response.")

    answer = answer.strip()
    if not answer:
        logger.error(
            "Hugging Face Gradio returned an empty answer",
            extra={"response_type": type(result).__name__},
        )
        raise ModelUnavailableError("The AI model returned no answer.")
    return answer


async def generate_grounded_answer(question: str, context: list[dict], history: list[dict]) -> str:
    if not HF_SPACE_ID:
        logger.error("Hugging Face Space ID is not configured")
        raise ModelUnavailableError(
            "The AI model is not configured yet. Add the Hugging Face Space ID to finish setup."
        )

    context_text = _format_context(context, history)
    started_at = time.perf_counter()
    logger.info(
        "Hugging Face Gradio request started",
        extra={
            "space_id": HF_SPACE_ID,
            "api_name": API_NAME,
            "context_count": len(context),
            "history_count": len(history[-6:]),
            "timeout_seconds": HF_REQUEST_TIMEOUT_SECONDS,
        },
    )
    try:
        result = await asyncio.to_thread(_predict_answer, question, context_text)
    except Exception as exc:
        failure_kind = _failure_kind(exc)
        logger.error(
            "Hugging Face Gradio request completed with failure",
            extra={
                "space_id": HF_SPACE_ID,
                "api_name": API_NAME,
                "failure_kind": failure_kind,
                "exception_class": type(exc).__name__,
                "http_status_code": _http_status_code(exc),
                "duration_ms": round((time.perf_counter() - started_at) * 1000),
            },
        )
        if failure_kind == "timeout":
            raise ModelUnavailableError(
                "The AI model timed out. Please try again shortly."
            ) from exc
        if failure_kind == "zerogpu_quota_exceeded":
            raise ModelUnavailableError(
                "The AI model is temporarily at capacity. Please try again later."
            ) from exc
        raise ModelUnavailableError(
            "The AI model is temporarily unavailable. Please try again shortly."
        ) from exc

    try:
        answer = _extract_answer(result)
    except ModelUnavailableError as exc:
        logger.error(
            "Hugging Face Gradio request completed with invalid response",
            extra={
                "space_id": HF_SPACE_ID,
                "api_name": API_NAME,
                "failure_kind": "invalid_response",
                "exception_class": type(exc).__name__,
                "duration_ms": round((time.perf_counter() - started_at) * 1000),
                "response_type": type(result).__name__,
            },
        )
        raise

    logger.info(
        "Hugging Face Gradio request completed successfully",
        extra={
            "space_id": HF_SPACE_ID,
            "api_name": API_NAME,
            "duration_ms": round((time.perf_counter() - started_at) * 1000),
            "response_type": type(result).__name__,
            "answer_length": len(answer),
        },
    )
    return answer
