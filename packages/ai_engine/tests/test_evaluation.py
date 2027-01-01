from collections.abc import Mapping

from ai_engine.evaluation import Example, mark, measure
from ai_engine.provider import Answer, InvalidReadingError, ProviderName, RawReading


class Prepared:
    """Answers every description with the same reading. It is not a language model."""

    name: ProviderName = "local"

    def __init__(self, reading: Mapping[str, object] | None) -> None:
        self.reading = reading

    def read(self, description: str) -> Answer:
        if self.reading is None:
            raise InvalidReadingError("no")
        return Answer(RawReading.model_validate(self.reading), "prepared", 0, 0)


def test_marks() -> None:
    assert mark("layers", None, None) is None
    assert mark("layers", 2, 2) == "right"
    assert mark("layers", 2, None) == "missed"
    assert mark("layers", 2, 1) == "wrong"
    assert mark("layers", None, 1) == "wrong"  # Invented.
    assert mark("color", "haki", "Haki yeşili") == "right"


def test_a_measurement() -> None:
    reading = {
        "layers": {"value": 2, "quote": "çift kat"},
        "width": {"millimetres": 200, "measured_on": "finished", "quote": "en 20 cm"},
        "structure": {"kind": "rib", "knit": 2, "purl": 2, "quote": "2x2 lastik"},
        "gauge": {"stitches_per_10cm": 40, "rows_per_10cm": 50, "quote": "40 ilmek 50 sıra"},
    }
    text = "çift kat, en 20 cm, 2x2 lastik, 40 ilmek 50 sıra, mavi"
    right = {"layers": 2, "width_mm": 400, "structure": "rib 2x2", "gauge": [40, 50]}
    score = measure([Example(text, right), Example(text, {"color": "mavi"})], Prepared(reading))
    assert dict(score.marks) == {"right": 4, "wrong": 4, "missed": 1}
    assert (score.perfect, score.failed, len(score.notes)) == (1, 0, 1)


def test_an_answer_that_fails() -> None:
    score = measure([Example("bere", {})], Prepared(None))
    assert (score.failed, score.perfect, len(score.seconds)) == (1, 0, 1)
