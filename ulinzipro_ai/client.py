
import os
import time
from typing import Any, Optional, TYPE_CHECKING

import httpx

from .exceptions import (
    AuthenticationError,
    NotFoundError,
    RateLimitError,
    UlinziproError,
    ValidationError,
)
from .resources.agents import AgentsResource
from .resources.policies import PoliciesResource
from .resources.events import EventsResource

if TYPE_CHECKING:
    from .governed import GovernedContext


__version__ = "1.0.0"

DEFAULT_BASE_URL = "https://ai.ulinzipro.com/api/ai"


class Client:
    """
    Ulinzipro AI Defender API client.

    Usage:
        client = Client(api_key="aiagt_...")

        agent = client.agents.create(
            name="my-bot",
            integration_type="sdk_python"
        )
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 10.0,
        max_retries: int = 3,
    ):
        self.api_key = (
            api_key
            or os.environ.get("ULINZIPRO_AI_API_KEY")
        )

        if not self.api_key:
            raise ValueError(
                "api_key is required. Pass it as an argument "
                "or set ULINZIPRO_AI_API_KEY."
            )

        self.base_url = (
            base_url
            or os.environ.get("ULINZIPRO_AI_BASE_URL")
            or DEFAULT_BASE_URL
        ).rstrip("/")

        self.timeout = timeout
        self.max_retries = max_retries

        self._http = httpx.Client(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json",
                "User-Agent": f"ulinzipro-ai-python/{__version__}",
            },
            timeout=self.timeout,
        )

        # Resource namespaces
        self.agents = AgentsResource(self)
        self.policies = PoliciesResource(self)
        self.events = EventsResource(self)

    # --------------------------------------------------
    # Context manager support
    # --------------------------------------------------

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        self._http.close()

    # --------------------------------------------------
    # Governed execution
    # --------------------------------------------------

    def governed(
        self,
        agent_id: int,
        action: str,
        target: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> "GovernedContext":
        """
        Context manager for governed agent operations.

        Usage:
            with client.governed(
                agent_id=42,
                action="db.write",
                target="users"
            ):
                db.write(...)
        """

        from .governed import GovernedContext

        return GovernedContext(
            client=self,
            agent_id=agent_id,
            action=action,
            target=target,
            context=context,
        )

    # --------------------------------------------------
    # Low-level request (used by all resources)
    # --------------------------------------------------

    def request(
        self,
        method: str,
        path: str,
        json: Optional[dict] = None,
        params: Optional[dict] = None,
    ) -> dict[str, Any]:

        attempt = 0
        last_error: Optional[Exception] = None

        while attempt < self.max_retries:
            try:
                response = self._http.request(
                    method=method,
                    url=path,
                    json=json,
                    params=params,
                )

                return self._handle_response(response)

            except RateLimitError as e:
                attempt += 1

                if attempt >= self.max_retries:
                    raise

                time.sleep(2 ** attempt)
                last_error = e

            except (
                httpx.RequestError,
                httpx.TimeoutException,
            ) as e:

                attempt += 1

                if attempt >= self.max_retries:
                    raise UlinziproError(
                        f"Network error after {attempt} attempts: {e}"
                    ) from e

                time.sleep(2 ** attempt)
                last_error = e

        raise UlinziproError(
            f"Request failed after {self.max_retries} attempts: {last_error}"
        )

    # --------------------------------------------------
    # Response handling
    # --------------------------------------------------

    def _handle_response(
        self,
        response: httpx.Response,
    ) -> dict[str, Any]:

        body = self._safe_json(response)

        if response.status_code == 401:
            msg = body.get("message") or "Invalid or expired API key"

            raise AuthenticationError(msg, 401, body)

        if response.status_code == 403:
            msg = body.get("message") or "Forbidden — check token permissions"

            raise AuthenticationError(msg, 403, body)

        if response.status_code == 404:
            msg = body.get("message") or "Resource not found"

            raise NotFoundError(msg, 404, body)

        if response.status_code == 422:
            detail = body.get("message")

            if not detail:
                errors = body.get("errors")

                if isinstance(errors, dict):
                    detail = "; ".join(
                        f"{k}: {', '.join(v) if isinstance(v, list) else v}"
                        for k, v in errors.items()
                    )
                else:
                    detail = (
                        str(errors)
                        if errors
                        else "Validation failed"
                    )

            raise ValidationError(
                f"Validation failed — {detail}",
                422,
                body,
            )

        if response.status_code == 429:
            msg = body.get("message") or "Rate limit exceeded"

            raise RateLimitError(msg, 429, body)

        if response.status_code >= 500:
            msg = body.get("message") or (
                f"Server error: {response.status_code}"
            )

            raise UlinziproError(
                msg,
                response.status_code,
                body,
            )

        if not response.is_success:
            msg = body.get("message") or (
                f"Request failed: {response.status_code}"
            )

            raise UlinziproError(
                msg,
                response.status_code,
                body,
            )

        return body

    # --------------------------------------------------
    # Safe JSON decoding
    # --------------------------------------------------

    @staticmethod
    def _safe_json(
        response: httpx.Response,
    ) -> dict[str, Any]:

        try:
            return response.json() if response.content else {}

        except Exception:
            return {
                "raw": response.text[:500]
            }
