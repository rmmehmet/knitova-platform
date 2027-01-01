from decimal import Decimal

import pytest
from pydantic import ValidationError

from knit_engine.finishing import Darts


def test_darts_state_their_count_and_height() -> None:
    darts = Darts(count=4, height_mm=Decimal(90))

    assert (darts.count, darts.height_mm) == (4, Decimal(90))


@pytest.mark.parametrize(
    ("field", "value"),
    [("count", 0), ("count", None), ("height_mm", 0), ("height_mm", 501), ("height_mm", "NaN")],
)
def test_rejects_impossible_darts(field: str, value: object) -> None:
    with pytest.raises(ValidationError, match=field):
        Darts.model_validate({"count": 4, "height_mm": 90, field: value})


def test_dart_count_is_required() -> None:
    with pytest.raises(ValidationError, match="count"):
        Darts.model_validate({"height_mm": 90})
