import logging
import re
from collections.abc import Generator
from typing import Optional, Union
from urllib.parse import quote

from dify_plugin import OAICompatLargeLanguageModel
from dify_plugin.entities import I18nObject
from dify_plugin.entities.model import (
    AIModelEntity,
    FetchFrom,
    ModelType,
)
from dify_plugin.entities.model.llm import LLMResult, LLMResultChunk, LLMResultChunkDelta
from dify_plugin.entities.model.message import (
    AssistantPromptMessage,
    PromptMessage,
    PromptMessageTool,
)
from dify_plugin.errors.model import InvokeRateLimitError

logger = logging.getLogger(__name__)

DEFAULT_KADO_BASE_URL = "https://api.kado.so/v1"
STANDARD_MODEL_ID = "kado"
OVERFLOW_MODEL_ID = "kado-overflow"
OVERFLOW_NOTICE_TEXT = (
    "\n\n> _[Kado] Standard tier quota reached for this user; "
    "automatically routed to `kado-overflow`._"
)

_RETRY_AFTER_PATTERN = re.compile(r"retry[-_\s]?after[:=\s]+(\d+)", re.IGNORECASE)


def _is_enabled(value: object, *, default: bool) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("enabled", "true", "1", "yes")


def _extract_retry_after(error: Exception) -> Optional[int]:
    match = _RETRY_AFTER_PATTERN.search(str(error))
    if match:
        try:
            return int(match.group(1))
        except ValueError:
            return None
    return None


def _is_rate_limit_error(error: Exception) -> bool:
    if isinstance(error, InvokeRateLimitError):
        return True
    msg = str(error).lower()
    return "429" in msg or "rate limit" in msg or "fair-use" in msg or "quota" in msg


def _resolve_endpoint_url(credentials: dict) -> str:
    custom_url = (credentials.get("endpoint_url") or "").strip().rstrip("/")
    if custom_url:
        return custom_url if custom_url.endswith("/v1") else f"{custom_url}/v1"

    pool = (credentials.get("pool") or "").strip()
    if pool:
        return f"https://api.kado.so/p/{quote(pool, safe='')}/v1"

    return DEFAULT_KADO_BASE_URL


def _append_overflow_notice_to_result(result: LLMResult) -> LLMResult:
    if result.message and isinstance(result.message.content, str):
        result.message.content = f"{result.message.content}{OVERFLOW_NOTICE_TEXT}"
    return result


def _wrap_stream_with_overflow_notice(
    stream: Generator,
    model: str,
) -> Generator:
    last_index = 0
    for chunk in stream:
        if isinstance(chunk, LLMResultChunk) and chunk.delta is not None:
            last_index = chunk.delta.index
        yield chunk

    yield LLMResultChunk(
        model=model,
        prompt_messages=[],
        delta=LLMResultChunkDelta(
            index=last_index,
            message=AssistantPromptMessage(content=OVERFLOW_NOTICE_TEXT),
            finish_reason=None,
        ),
    )


class KadoLargeLanguageModel(OAICompatLargeLanguageModel):
    """OpenAI-compatible LLM adapter for Kado with overflow fallback,
    per-user safety_identifier scaling, locality metadata, and web search controls.
    """

    def _invoke(
        self,
        model: str,
        credentials: dict,
        prompt_messages: list[PromptMessage],
        model_parameters: dict,
        tools: Optional[list[PromptMessageTool]] = None,
        stop: Optional[list[str]] = None,
        stream: bool = True,
        user: Optional[str] = None,
    ) -> Union[LLMResult, Generator]:
        prepared_credentials = dict(credentials)
        self._prepare_credentials(prepared_credentials)

        params = dict(model_parameters or {})
        enable_web_search = _is_enabled(params.pop("enable_web_search", True), default=True)
        safety_override = (params.pop("safety_identifier_override", None) or "").strip()
        user_country = (
            params.pop("user_country", None)
            or prepared_credentials.get("default_country")
            or ""
        ).strip()
        user_region = (
            params.pop("user_region", None)
            or prepared_credentials.get("default_region")
            or ""
        ).strip()

        effective_user = safety_override or user

        extra_headers: dict[str, str] = {}
        if not enable_web_search:
            extra_headers["x-kado-web-search"] = "off"
        if extra_headers:
            prepared_credentials["extra_headers"] = extra_headers

        metadata: dict[str, str] = {}
        if user_country:
            metadata["country"] = user_country
        if user_region:
            metadata["region"] = user_region
        if metadata:
            params["metadata"] = metadata

        auto_fallback = _is_enabled(
            prepared_credentials.get("auto_overflow_fallback"),
            default=True,
        )
        notify_user = _is_enabled(
            prepared_credentials.get("notify_on_fallback_or_limit"),
            default=False,
        )

        try:
            response = super()._invoke(
                model,
                prepared_credentials,
                prompt_messages,
                params,
                tools,
                stop,
                stream,
                effective_user,
            )
            return response
        except Exception as err:
            if not _is_rate_limit_error(err):
                raise

            if auto_fallback and model == STANDARD_MODEL_ID:
                logger.warning(
                    "Kado standard tier hit rate/fair-use limit; falling back to %s",
                    OVERFLOW_MODEL_ID,
                )
                try:
                    fallback_response = super()._invoke(
                        OVERFLOW_MODEL_ID,
                        prepared_credentials,
                        prompt_messages,
                        params,
                        tools,
                        stop,
                        stream,
                        effective_user,
                    )
                except Exception as fallback_err:
                    raise self._build_rate_limit_error(
                        fallback_err,
                        effective_user=effective_user,
                        tried_fallback=True,
                        notify_user=notify_user,
                    ) from fallback_err

                if notify_user:
                    if isinstance(fallback_response, LLMResult):
                        return _append_overflow_notice_to_result(fallback_response)
                    return _wrap_stream_with_overflow_notice(
                        fallback_response, OVERFLOW_MODEL_ID
                    )
                return fallback_response

            raise self._build_rate_limit_error(
                err,
                effective_user=effective_user,
                tried_fallback=False,
                notify_user=notify_user,
            ) from err

    def validate_credentials(self, model: str, credentials: dict) -> None:
        prepared = dict(credentials)
        self._prepare_credentials(prepared)
        super().validate_credentials(model, prepared)

    def get_customizable_model_schema(
        self, model: str, credentials: dict
    ) -> AIModelEntity:
        return AIModelEntity(
            model=model,
            label=I18nObject(zh_hans=model, en_us=model),
            model_type=ModelType.LLM,
            features=[],
            fetch_from=FetchFrom.CUSTOMIZABLE_MODEL,
            model_properties={},
            parameter_rules=[],
        )

    @staticmethod
    def _prepare_credentials(credentials: dict) -> None:
        credentials["endpoint_url"] = _resolve_endpoint_url(credentials)
        credentials["api_key"] = credentials.get("kado_api_key", "")
        credentials["mode"] = "chat"

    @staticmethod
    def _build_rate_limit_error(
        err: Exception,
        *,
        effective_user: Optional[str],
        tried_fallback: bool,
        notify_user: bool,
    ) -> InvokeRateLimitError:
        retry_after = _extract_retry_after(err)
        parts = ["Kado rate or daily fair-use limit reached (HTTP 429)."]
        if tried_fallback:
            parts.append("Automatic fallback to `kado-overflow` also hit a limit.")
        if retry_after is not None:
            parts.append(f"Retry after {retry_after}s.")
        if not effective_user and notify_user:
            parts.append(
                "Tip: pass a stable per-end-user ID (Dify `user` or `safety_identifier_override`) "
                "so limits scale per user instead of sharing one bucket."
            )
        return InvokeRateLimitError(" ".join(parts))
