import logging
from collections.abc import Mapping

import requests
from dify_plugin import ModelProvider
from dify_plugin.errors.model import CredentialsValidateFailedError

logger = logging.getLogger(__name__)

DEFAULT_KADO_BASE_URL = "https://api.kado.so/v1"


class KadoModelProvider(ModelProvider):
    def validate_provider_credentials(self, credentials: Mapping) -> None:
        """Validate Kado API credentials against GET /v1/models."""
        try:
            api_key = credentials.get("kado_api_key")
            if not api_key:
                raise CredentialsValidateFailedError("Kado API key is required")

            endpoint_url = (
                credentials.get("endpoint_url") or DEFAULT_KADO_BASE_URL
            ).rstrip("/")
            if not endpoint_url.endswith("/v1"):
                endpoint_url = f"{endpoint_url}/v1"

            response = requests.get(
                f"{endpoint_url}/models",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                timeout=10,
            )

            if response.status_code in (401, 403):
                raise CredentialsValidateFailedError(
                    "Invalid Kado API key or unauthorized access"
                )
            if response.status_code != 200:
                raise CredentialsValidateFailedError(
                    f"Failed to validate credentials: HTTP {response.status_code}"
                )

            logger.info("Kado credentials validated successfully")
        except CredentialsValidateFailedError:
            raise
        except requests.exceptions.RequestException as ex:
            logger.exception("Failed to connect to Kado API")
            raise CredentialsValidateFailedError(f"Connection error: {ex}") from ex
        except Exception as ex:
            logger.exception("Kado credentials validation failed")
            raise CredentialsValidateFailedError(str(ex)) from ex
