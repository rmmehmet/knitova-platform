"""The requests go to a prepared transport. No model runs here."""

import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from ai_engine.local import _EXAMPLES, _NOTHING, LocalProvider
from ai_engine.proposal import propose
from ai_engine.provider import (
    Answer,
    InvalidReadingError,
    ProviderName,
    ProviderUnavailableError,
    RawReading,
)

READING = json.dumps({"layers": {"value": 2, "quote": "çift kat"}})


def message(text: str, done_reason: str = "stop") -> dict[str, Any]:
    return {
        "message": {"role": "assistant", "content": text},
        "done_reason": done_reason,
        "prompt_eval_count": 12,
        "eval_count": 34,
    }


def provider(handler: Callable[[httpx2.Request], httpx2.Response]) -> LocalProvider:
    return LocalProvider(
        "test-model", http_client=httpx2.Client(transport=httpx2.MockTransport(handler))
    )


def test_the_description_stays_on_this_computer() -> None:
    sent: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        sent.append(request)
        return httpx2.Response(200, json=message(READING))

    result = provider(answer).read("çift kat bere")
    assert result.reading.layers and result.reading.layers.value == 2
    assert (result.model, result.input_tokens, result.output_tokens) == ("test-model", 12, 34)
    assert sent[0].url.host == "127.0.0.1"
    body = json.loads(sent[0].content)
    assert body["messages"][-1] == {"role": "user", "content": "çift kat bere"}
    assert "çift kat bere" not in json.dumps(body["messages"][:-1], ensure_ascii=False)
    assert "gauge" in body["format"]["required"]


def test_a_cloud_model_is_refused() -> None:
    with pytest.raises(ValueError, match="internet"):
        LocalProvider("some-model:120b-cloud")


@pytest.mark.parametrize(
    "body",
    [
        message(READING[:12], "length"),
        message('{"layers": {"value": 7, "quote": "x"}}'),
        message(""),
        {"done_reason": "stop"},
    ],
)
def test_an_answer_that_cannot_be_used(body: dict[str, Any]) -> None:
    with pytest.raises(InvalidReadingError):
        provider(lambda _: httpx2.Response(200, json=body)).read("bere")


def test_a_model_that_is_not_installed() -> None:
    with pytest.raises(ProviderUnavailableError):
        provider(lambda _: httpx2.Response(404, json={"error": "not found"})).read("bere")


def test_ollama_is_not_running() -> None:
    def fail(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("refused", request=request)

    with pytest.raises(ProviderUnavailableError):
        provider(fail).read("bere")


@pytest.mark.parametrize(("text", "reading"), _EXAMPLES)
def test_the_examples_for_the_model_are_correct_readings(
    text: str, reading: dict[str, Any]
) -> None:
    class Prepared:
        name: ProviderName = "local"

        def read(self, description: str) -> Answer:
            return Answer(RawReading.model_validate(_NOTHING | reading), "prepared", 0, 0)

    proposal = propose(text, Prepared(), 1).proposal
    assert len(proposal.unclear) == len(reading.get("conflicts", []))
    assert proposal.other_wishes == reading.get("other_wishes", [])
