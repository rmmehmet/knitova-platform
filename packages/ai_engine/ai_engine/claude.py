"""Claude, by Anthropic, as the language provider."""

import anthropic
import httpx2
from pydantic import ValidationError

from ai_engine.instructions import INSTRUCTIONS
from ai_engine.provider import (
    Answer,
    InvalidReadingError,
    ProviderName,
    ProviderRefusedError,
    ProviderUnavailableError,
    RawReading,
)

MODEL = "claude-opus-5-6"
_TIMEOUT_SECONDS = 60.0
# Room for the model's thinking; the answer itself is short.
_MAX_TOKENS = 16_000


class ClaudeProvider:
    name: ProviderName = "claude"

    def __init__(
        self, api_key: str, *, http_client: httpx2.Client | None = None, max_retries: int = 1
    ) -> None:
        # The key is always given: the library would otherwise look for one on this computer.
        self._client = anthropic.Anthropic(
            api_key=api_key,
            timeout=_TIMEOUT_SECONDS,
            max_retries=max_retries,
            http_client=http_client,
        )

    def read(self, description: str) -> Answer:
        try:
            answer = self._client.beta.messages.create(
                model=MODEL,
                max_tokens=_MAX_TOKENS,
                system=INSTRUCTIONS,
                messages=[{"role": "user", "content": description}],
                output_config={
                    "effort": "low",
                    "format": {
                        "type": "json_schema",
                        "schema": anthropic.transform_schema(RawReading),
                    },
                },
                # After a mistaken refusal another Claude model may answer.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.APIError as error:
            raise ProviderUnavailableError(type(error).__name__) from None
        if answer.stop_reason == "refusal":
            raise ProviderRefusedError("The provider declined to answer.")
        if answer.stop_reason != "end_turn":
            raise InvalidReadingError(f"The answer ended with {answer.stop_reason}.")
        texts = [block.text for block in answer.content if block.type == "text"]
        try:
            reading = RawReading.model_validate_json(texts[-1] if texts else "")
        except ValidationError:
            # Without the cause, because it repeats the answer.
            raise InvalidReadingError("The answer does not have the agreed structure.") from None
        return Answer(
            reading=reading,
            model=answer.model,
            input_tokens=answer.usage.input_tokens,
            output_tokens=answer.usage.output_tokens,
        )
