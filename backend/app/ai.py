"""The connection to an AI. The rest of the app only knows the AiProvider interface."""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from collections import deque
from collections.abc import Awaitable, Callable

import httpx
from pydantic import BaseModel

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
TIMEOUT = 20  # seconds for one attempt
ATTEMPTS = 2  # so one retry
RETRY_DELAY = 2  # seconds
MAX_ANSWER_TOKENS = 2_048
DAY = 24 * 60 * 60

logger = logging.getLogger(__name__)


class AiUnavailable(Exception):
    """The AI gave no usable answer. Callers catch only this, whatever went wrong."""


class AiProvider(ABC):
    name: str

    @abstractmethod
    async def ask[Answer: BaseModel](
        self, instructions: str, data: str, answer_type: type[Answer]
    ) -> Answer:
        """Return a checked answer, or raise AiUnavailable.

        `instructions` are ours. `data` comes from strangers, so it is sent separately.
        """


class CallLimiter:
    """Counts our own calls, so we stop before the provider's limits do it for us."""

    def __init__(
        self, per_minute: int, per_day: int, monotonic: Callable[[], float] = time.monotonic
    ):
        self._per_minute = per_minute
        self._per_day = per_day
        self._monotonic = monotonic
        self._calls: deque[float] = deque()  # times of calls in the last 24 hours

    def use_one(self) -> None:
        """Count one call, or raise AiUnavailable if there are none left."""
        now = self._monotonic()
        while self._calls and self._calls[0] <= now - DAY:
            self._calls.popleft()
        if len(self._calls) >= self._per_day:
            raise AiUnavailable("daily call limit reached")
        if sum(1 for call in self._calls if call > now - 60) >= self._per_minute:
            raise AiUnavailable("call limit per minute reached")
        self._calls.append(now)


class TemporaryError(Exception):
    """Worth one more try."""


class GeminiProvider(AiProvider):
    name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str,
        limiter: CallLimiter,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self._url = GEMINI_URL.format(model=model)
        # In a header and not in the URL, because URLs end up in logs.
        self._headers = {"x-goog-api-key": api_key}
        self._limiter = limiter
        self._sleep = sleep
        self._transport = transport  # tests pass in a fake server

    async def ask[Answer: BaseModel](
        self, instructions: str, data: str, answer_type: type[Answer]
    ) -> Answer:
        body = {
            "systemInstruction": {"parts": [{"text": instructions}]},
            "contents": [{"role": "user", "parts": [{"text": data}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseJsonSchema": answer_type.model_json_schema(),
                "maxOutputTokens": MAX_ANSWER_TOKENS,
            },
        }
        response = await self._send_with_retry(body)
        try:
            # Gemini was asked for this format, but check it anyway.
            return answer_type.model_validate_json(self._answer_text(response))
        except (ValueError, LookupError, TypeError, AttributeError):
            # A blocked or cut-off answer also ends up here.
            raise AiUnavailable("the answer was not in the expected format") from None

    async def _send_with_retry(self, body: dict) -> httpx.Response:
        for attempt in range(1, ATTEMPTS + 1):
            self._limiter.use_one()  # a retry uses up quota too
            try:
                return await self._send(body)
            except TemporaryError as error:
                logger.warning("Gemini attempt %d of %d failed: %s", attempt, ATTEMPTS, error)
                if attempt == ATTEMPTS:
                    raise AiUnavailable(str(error)) from None
                await self._sleep(RETRY_DELAY)
        raise AssertionError("unreachable")

    async def _send(self, body: dict) -> httpx.Response:
        try:
            # One limit for the whole attempt. httpx's own limits are for each step.
            async with (
                asyncio.timeout(TIMEOUT),
                httpx.AsyncClient(timeout=None, transport=self._transport) as client,
            ):
                response = await client.post(self._url, headers=self._headers, json=body)
        except TimeoutError:
            raise TemporaryError("no answer in time") from None
        except httpx.HTTPError as error:
            raise TemporaryError(f"connection failed ({type(error).__name__})") from None
        if response.status_code >= 500:
            raise TemporaryError(f"server error {response.status_code}")
        if response.status_code != 200:
            # For example a wrong key (400 or 403) or too many calls (429). Trying again
            # straight away would not help.
            logger.warning("Gemini refused the request: HTTP %d", response.status_code)
            raise AiUnavailable(f"request refused ({response.status_code})")
        return response

    @staticmethod
    def _answer_text(response: httpx.Response) -> str:
        parts = response.json()["candidates"][0]["content"]["parts"]
        # Skip any of the model's own thinking.
        return "".join(part.get("text", "") for part in parts if not part.get("thought"))


class FakeProvider(AiProvider):
    """Gives prepared answers, for tests and for running without a key."""

    name = "fake"

    def __init__(self, answers: list[BaseModel]):
        self._answers = {type(answer): answer for answer in answers}

    async def ask[Answer: BaseModel](
        self, instructions: str, data: str, answer_type: type[Answer]
    ) -> Answer:
        if answer_type not in self._answers:
            raise AiUnavailable("no prepared answer")
        return self._answers[answer_type]
