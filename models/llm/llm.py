from collections.abc import Generator
from typing import Optional, Union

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


class KadoLargeLanguageModel(OAICompatLargeLanguageModel):
    """OpenAI-compatible LLM adapter for Kado."""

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
        self._prepare_credentials(credentials)
        return super()._invoke(
            model,
            credentials,
            prompt_messages,
            model_parameters,
            tools,
            stop,
            stream,
            user,
        )

    def validate_credentials(self, model: str, credentials: dict) -> None:
        self._prepare_credentials(credentials)
        super().validate_credentials(model, credentials)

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
        endpoint_url = (
            credentials.get("endpoint_url") or DEFAULT_KADO_BASE_URL
        ).rstrip("/")
        if not endpoint_url.endswith("/v1"):
            endpoint_url = f"{endpoint_url}/v1"

        credentials["endpoint_url"] = endpoint_url
        credentials["api_key"] = credentials.get("kado_api_key", "")
        credentials["mode"] = "chat"
