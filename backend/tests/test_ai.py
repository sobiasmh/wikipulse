import asyncio
import json

import httpx
import pytest
from pydantic import BaseModel

from app.ai import DAY, AiUnavailable, CallLimiter, FakeProvider, GeminiProvider

KEY = "secret-test-key"


class Colour(BaseModel):
    name: str


def reply(text: str) -> httpx.Response:
    """A successful answer in Gemini's format."""
    return httpx.Response(
        200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]}
    )


GOOD = reply('{"name": "blue"}')


class FakeGemini:
    """Stands in for Google's server, giving one prepared reply per call."""

    def __init__(self, *replies: httpx.Response | Exception, per_minute: int = 10):
        self.replies = list(replies)
        self.requests: list[httpx.Request] = []
        self.waits: list[float] = []
        self.provider = GeminiProvider(
            KEY,
            "test-model",
            CallLimiter(per_minute, per_day=100),
            sleep=self.sleep,
            transport=httpx.MockTransport(self.handle),
        )

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        result = self.replies.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    async def sleep(self, seconds: float) -> None:
        self.waits.append(seconds)

    def ask(self) -> Colour:
        return asyncio.run(self.provider.ask("Pick a colour.", "untrusted text", Colour))


def test_good_answer_is_returned():
    assert FakeGemini(GOOD).ask() == Colour(name="blue")


def test_instructions_and_data_are_sent_separately():
    gemini = FakeGemini(GOOD)
    gemini.ask()
    body = json.loads(gemini.requests[0].content)
    assert body["systemInstruction"]["parts"] == [{"text": "Pick a colour."}]
    assert body["contents"] == [{"role": "user", "parts": [{"text": "untrusted text"}]}]
    assert body["generationConfig"]["responseJsonSchema"] == Colour.model_json_schema()


def test_key_is_sent_in_a_header_and_not_in_the_url():
    gemini = FakeGemini(GOOD)
    gemini.ask()
    assert gemini.requests[0].headers["x-goog-api-key"] == KEY
    assert KEY not in str(gemini.requests[0].url)


@pytest.mark.parametrize("failure", [httpx.Response(503), httpx.ConnectError("no network")])
def test_temporary_failure_is_tried_once_more(failure):
    gemini = FakeGemini(failure, GOOD)
    assert gemini.ask() == Colour(name="blue")
    assert len(gemini.waits) == 1


def test_gives_up_after_the_retry():
    gemini = FakeGemini(httpx.Response(500), httpx.Response(500), GOOD)
    with pytest.raises(AiUnavailable, match="500"):
        gemini.ask()
    assert len(gemini.requests) == 2


@pytest.mark.parametrize("status", [400, 403, 429])
def test_refused_request_is_not_retried(status):
    gemini = FakeGemini(httpx.Response(status), GOOD)
    with pytest.raises(AiUnavailable, match=str(status)):
        gemini.ask()
    assert len(gemini.requests) == 1


def test_slow_answer_times_out(monkeypatch):
    monkeypatch.setattr("app.ai.TIMEOUT", 0.01)

    async def never_answer(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(60)
        return GOOD

    gemini = FakeGemini()
    gemini.provider._transport = httpx.MockTransport(never_answer)
    with pytest.raises(AiUnavailable, match="in time"):
        gemini.ask()


@pytest.mark.parametrize(
    "bad_reply",
    [
        reply("not json"),
        reply('{"wrong": "field"}'),
        reply('{"name": "bl'),  # cut off
        httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}}),
        httpx.Response(200, json={"candidates": [{"finishReason": "SAFETY"}]}),
        httpx.Response(200, json=[]),
        httpx.Response(200, text="<html>"),
    ],
)
def test_unusable_answers(bad_reply):
    with pytest.raises(AiUnavailable, match="expected format"):
        FakeGemini(bad_reply).ask()


def test_key_is_never_logged(caplog):
    caplog.set_level("DEBUG")
    with pytest.raises(AiUnavailable) as error:
        FakeGemini(httpx.Response(500), httpx.Response(403)).ask()
    assert caplog.records
    assert KEY not in caplog.text
    assert KEY not in str(error.value)


def test_retry_counts_towards_the_limit():
    gemini = FakeGemini(httpx.Response(500), GOOD, per_minute=1)
    with pytest.raises(AiUnavailable, match="per minute"):
        gemini.ask()
    assert len(gemini.requests) == 1


class TestCallLimiter:
    def setup_method(self):
        self.now = 1_000.0

    def limiter(self, per_minute: int, per_day: int) -> CallLimiter:
        return CallLimiter(per_minute, per_day, monotonic=lambda: self.now)

    def test_minute_limit_frees_up_after_a_minute(self):
        limiter = self.limiter(per_minute=2, per_day=100)
        limiter.use_one()
        limiter.use_one()
        with pytest.raises(AiUnavailable, match="per minute"):
            limiter.use_one()
        self.now += 60
        limiter.use_one()

    def test_day_limit_frees_up_after_a_day(self):
        limiter = self.limiter(per_minute=100, per_day=1)
        limiter.use_one()
        self.now += DAY - 1
        with pytest.raises(AiUnavailable, match="daily"):
            limiter.use_one()
        self.now += 1
        limiter.use_one()


def test_fake_provider_gives_the_prepared_answer():
    provider = FakeProvider([Colour(name="red")])
    assert asyncio.run(provider.ask("", "", Colour)) == Colour(name="red")


def test_fake_provider_without_an_answer_is_unavailable():
    with pytest.raises(AiUnavailable):
        asyncio.run(FakeProvider([]).ask("", "", Colour))
