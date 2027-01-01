"""The requests go to a prepared transport, never to the internet."""

import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from ai_engine.claude import MODEL, ClaudeProvider
from ai_engine.provider import InvalidReadingError, ProviderRefusedError, ProviderUnavailableError

READING = {"layers": {"value": 2, "quote": "çift kat"}}


def message(text: str, stop_reason: str = "end_turn") -> dict[str, Any]:
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": MODEL,
        "content": [{"type": "text", "text": text}],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 12, "output_tokens": 34},
    }


def provider(handler: Callable[[httpx2.Request], httpx2.Response]) -> ClaudeProvider:
    client = httpx2.Client(transport=httpx2.MockTransport(handler))
    return ClaudeProvider("test-key", http_client=client, max_retries=0)


def test_only_the_description_is_sent_as_data() -> None:
    sent: list[dict[str, Any]] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        sent.append(json.loads(request.content))
        return httpx2.Response(200, json=message(json.dumps(READING)))

    result = provider(answer).read("çift kat bere")
    assert result.reading.layers and result.reading.layers.value == 2
    assert (result.model, result.input_tokens, result.output_tokens) == (MODEL, 12, 34)
    assert sent[0]["model"] == MODEL
    assert sent[0]["messages"] == [{"role": "user", "content": "çift kat bere"}]
    assert "çift kat bere" not in json.dumps(sent[0]["system"], ensure_ascii=False)
    assert sent[0]["output_config"]["format"]["type"] == "json_schema"


@pytest.mark.parametrize(
    ("body", "error"),
    [
        (message("", "refusal"), ProviderRefusedError),
        (message('{"layers": {"val', "max_tokens"), InvalidReadingError),
        (message("{}", "schema_enforcement_failed"), InvalidReadingError),
        (message('{"layers": {"value": 7, "quote": "x"}}'), InvalidReadingError),
        (message("") | {"content": []}, InvalidReadingError),
    ],
)
def test_an_answer_that_cannot_be_used(body: dict[str, Any], error: type[Exception]) -> None:
    with pytest.raises(error):
        provider(lambda _: httpx2.Response(200, json=body)).read("bere")


@pytest.mark.parametrize("status", [401, 429, 500])
def test_a_provider_that_does_not_answer(status: int) -> None:
    body = {"type": "error", "error": {"type": "api_error", "message": "no"}}
    with pytest.raises(ProviderUnavailableError):
        provider(lambda _: httpx2.Response(status, json=body)).read("bere")


def test_no_connection() -> None:
    def fail(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("offline", request=request)

    with pytest.raises(ProviderUnavailableError):
        provider(fail).read("bere")
