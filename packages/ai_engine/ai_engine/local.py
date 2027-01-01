"""A free model that Ollama runs on our own computer, as the language provider."""

import json
from typing import Any

import httpx2
from pydantic import ValidationError

from ai_engine.instructions import INSTRUCTIONS
from ai_engine.provider import (
    Answer,
    InvalidReadingError,
    ProviderName,
    ProviderUnavailableError,
    RawReading,
)

# Only this computer. Descriptions must not reach another one by a wrong setting.
_ADDRESS = "http://127.0.0.1:11434"
# The first request also loads the model, which takes longer.
_TIMEOUT_SECONDS = 120.0
_CONTEXT_TOKENS = 4096
_MAX_ANSWER_TOKENS = 1200

# A small model follows readings that it sees better than rules alone. None of these
# descriptions is in the evaluation.
_NOTHING: dict[str, Any] = {name: None for name in RawReading.model_fields} | {
    "conflicts": [],
    "other_wishes": [],
}
_EXAMPLES: list[tuple[str, dict[str, Any]]] = [
    (
        "Mavi düz bere, iki kat. Bitmiş ölçü en 22 cm, boy 27 cm. Kıvrım 65 mm, püsküllü.",
        {
            "layers": {"quote": "iki kat", "value": 2},
            "width": {"quote": "en 22 cm", "millimetres": 220, "measured_on": "finished"},
            "height": {"quote": "boy 27 cm", "millimetres": 270, "measured_on": "finished"},
            "turn_up": {"quote": "Kıvrım 65 mm", "millimetres": 65},
            "color": {"quote": "Mavi", "name": "Mavi", "display_hex": "#1F5FBF"},
            "other_wishes": ["püsküllü"],
        },
    ),
    ("Kalın ve yumuşak bir bere, hediye için.", {}),
    (
        "Düz örgü, pembe.",
        {
            "structure": {"quote": "Düz örgü", "kind": "plain", "knit": None, "purl": None},
            "color": {"quote": "pembe", "name": "pembe", "display_hex": "#F08CB4"},
        },
    ),
    (
        "Dikişli, 4x2 ribana, kumaş boyu 50 cm, 10 cm'de 35 ilmek 48 sıra. Boyu 20 cm kumaş.",
        {
            "construction": {"quote": "Dikişli", "value": "flat_seamed"},
            "height": {"quote": "kumaş boyu 50 cm", "millimetres": 500, "measured_on": "fabric"},
            "structure": {"quote": "4x2 ribana", "kind": "rib", "knit": 4, "purl": 2},
            "gauge": {
                "quote": "10 cm'de 35 ilmek 48 sıra",
                "stitches_per_10cm": 35,
                "rows_per_10cm": 48,
            },
            "conflicts": ["height_mm"],
        },
    ),
    (
        "Pink seamless beanie with a star motif, plain knit, one layer, no fold, head 54 cm.",
        {
            "layers": {"quote": "one layer", "value": 1},
            "construction": {"quote": "seamless", "value": "seamless"},
            "turn_up": {"quote": "no fold", "millimetres": 0},
            "structure": {"quote": "plain knit", "kind": "plain", "knit": None, "purl": None},
            "color": {"quote": "Pink", "name": "Pink", "display_hex": "#F08CB4"},
            "other_wishes": ["star motif"],
        },
    ),
]


def _schema() -> dict[str, Any]:
    """Every field is required, so that the model decides about each one."""
    schema = RawReading.model_json_schema()
    for part in (schema, *schema["$defs"].values()):
        if "properties" in part:
            part["required"] = list(part["properties"])
    return schema


def _examples() -> list[dict[str, str]]:
    return [
        message
        for text, reading in _EXAMPLES
        for message in (
            {"role": "user", "content": text},
            {"role": "assistant", "content": json.dumps(_NOTHING | reading, ensure_ascii=False)},
        )
    ]


class LocalProvider:
    name: ProviderName = "local"

    def __init__(self, model: str, *, http_client: httpx2.Client | None = None) -> None:
        if "cloud" in model.lower():
            raise ValueError("Ollama sends requests for cloud models to the internet.")
        self._model = model
        # Without the proxy settings of the computer, which could lead elsewhere.
        self._client = http_client or httpx2.Client(timeout=_TIMEOUT_SECONDS, trust_env=False)

    def read(self, description: str) -> Answer:
        request = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": INSTRUCTIONS},
                *_examples(),
                {"role": "user", "content": description},
            ],
            "format": _schema(),
            "stream": False,
            "think": False,
            "options": {
                "temperature": 0,
                "seed": 1,
                "num_ctx": _CONTEXT_TOKENS,
                "num_predict": _MAX_ANSWER_TOKENS,
            },
        }
        try:
            response = self._client.post(f"{_ADDRESS}/api/chat", json=request)
            response.raise_for_status()
            answer: dict[str, Any] = response.json()
        except (httpx2.HTTPError, ValueError) as error:
            raise ProviderUnavailableError(type(error).__name__) from None
        if answer.get("done_reason") != "stop":
            raise InvalidReadingError("The answer is not complete.")
        try:
            reading = RawReading.model_validate_json(answer["message"]["content"])
        except (KeyError, TypeError, ValidationError):
            # Without the cause, because it repeats the answer.
            raise InvalidReadingError("The answer does not have the agreed structure.") from None
        return Answer(
            reading=reading,
            model=self._model,
            input_tokens=answer.get("prompt_eval_count", 0),
            output_tokens=answer.get("eval_count", 0),
        )
