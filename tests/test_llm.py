import json
import unittest
from unittest.mock import patch

from dify_plugin import OAICompatLargeLanguageModel
from dify_plugin.entities.model.message import PromptMessageTool, UserPromptMessage
from dify_plugin.errors.model import InvokeError, InvokeRateLimitError

from models.llm.llm import KadoLargeLanguageModel


class KadoModelTest(unittest.TestCase):
    def setUp(self):
        self.model = KadoLargeLanguageModel([])
        self.messages = [UserPromptMessage(content="Hello")]
        self.credentials = {"kado_api_key": "test-key"}

    @patch("requests.post")
    def test_http_429_is_returned_without_another_request(self, post):
        from requests import Response

        for stream in (False, True):
            for legacy in (
                {},
                {
                    "auto_overflow_fallback": "enabled",
                    "notify_on_fallback_or_limit": "enabled",
                },
            ):
                with self.subTest(stream=stream, legacy=legacy):
                    post.reset_mock()
                    response = Response()
                    response.status_code = 429
                    response._content = (
                        b'{"error":{"message":"Daily limit reached. Retry after 60s."}}'
                    )
                    post.return_value = response
                    with self.assertRaisesRegex(
                        InvokeError, "429.*Daily limit reached.*60s"
                    ):
                        self.model._invoke(
                            "kado",
                            self.credentials | legacy,
                            self.messages,
                            {},
                            stream=stream,
                        )
                    post.assert_called_once()
                    kwargs = post.call_args.kwargs
                    payload = kwargs.get("json") or json.loads(kwargs["data"])
                    self.assertEqual(payload["model"], "kado")

    @patch.object(OAICompatLargeLanguageModel, "_invoke")
    def test_preserves_sdk_error(self, invoke):
        for error in (
            InvokeRateLimitError("Retry after 60s"),
            ValueError("invalid quota setting"),
        ):
            with self.subTest(error=error):
                invoke.reset_mock()
                invoke.side_effect = error
                with self.assertRaises(type(error)) as raised:
                    self.model._invoke("kado", self.credentials, self.messages, {})
                invoke.assert_called_once()
                self.assertIs(raised.exception, error)

    @patch.object(OAICompatLargeLanguageModel, "_invoke")
    def test_preserves_custom_model_and_request_options(self, invoke):
        tool = PromptMessageTool(
            name="check", description="Check", parameters={"type": "object"}
        )
        params = {"enable_web_search": False, "user_country": "IN", "user_region": "KA"}
        result = self.model._invoke(
            "custom-model",
            self.credentials | {"pool": "my pool"},
            self.messages,
            params,
            tools=[tool],
            stop=["end"],
            stream=True,
            user="user-id",
        )
        self.assertIs(result, invoke.return_value)
        invoke.assert_called_once()
        model, credentials, messages, options, tools, stop, stream, user = (
            invoke.call_args.args
        )
        self.assertEqual(model, "custom-model")
        self.assertEqual(
            credentials["endpoint_url"], "https://api.kado.so/p/my%20pool/v1"
        )
        self.assertEqual(credentials["extra_headers"], {"x-kado-web-search": "off"})
        self.assertEqual(options, {"metadata": {"country": "IN", "region": "KA"}})
        self.assertEqual(
            (messages, tools, stop, stream, user),
            (self.messages, [tool], ["end"], True, "user-id"),
        )
