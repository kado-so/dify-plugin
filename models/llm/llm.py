from collections.abc import Generator
from urllib.parse import quote

from dify_plugin import OAICompatLargeLanguageModel
from dify_plugin.entities import I18nObject
from dify_plugin.entities.model import (
    AIModelEntity,
    FetchFrom,
    ModelType,
)
from dify_plugin.entities.model.llm import LLMResult
from dify_plugin.entities.model.message import (
    PromptMessage,
    PromptMessageTool,
)

DEFAULT_KADO_BASE_URL = "https://api.kado.so/v1"


def _is_enabled(value: object, *, default: bool) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("enabled", "true", "1", "yes")


def _resolve_endpoint_url(credentials: dict) -> str:
    custom_url = (credentials.get("endpoint_url") or "").strip().rstrip("/")
    if custom_url:
        return custom_url if custom_url.endswith("/v1") else f"{custom_url}/v1"

    pool = (credentials.get("pool") or "").strip()
    if pool:
        return f"https://api.kado.so/p/{quote(pool, safe='')}/v1"

    return DEFAULT_KADO_BASE_URL


class KadoLargeLanguageModel(OAICompatLargeLanguageModel):
    """Forward model requests with Kado's user, locality and search settings."""

    def _invoke(
        self,
        model: str,
        credentials: dict,
        prompt_messages: list[PromptMessage],
        model_parameters: dict,
        tools: list[PromptMessageTool] | None = None,
        stop: list[str] | None = None,
        stream: bool = True,
        user: str | None = None,
    ) -> LLMResult | Generator:
        prepared_credentials = dict(credentials)
        self._prepare_credentials(prepared_credentials)

        params = dict(model_parameters or {})
        enable_web_search = _is_enabled(
            params.pop("enable_web_search", True), default=True
        )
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

        return super()._invoke(
            model,
            prepared_credentials,
            prompt_messages,
            params,
            tools,
            stop,
            stream,
            effective_user,
        )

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
