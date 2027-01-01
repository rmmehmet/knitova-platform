from decimal import Decimal

import pytest
from pydantic import ValidationError

from knit_engine.gauge import Gauge, ValueSource


def make_gauge(wales: str = "20", courses: str = "28") -> Gauge:
    return Gauge(
        wales_per_10cm=Decimal(wales),
        courses_per_10cm=Decimal(courses),
        source=ValueSource.USER_CONFIRMED,
    )


def test_aspect_ratio_describes_a_wide_stitch() -> None:
    assert make_gauge(wales="20", courses="28").stitch_aspect_ratio == Decimal("1.4")


@pytest.mark.parametrize("value", ["0", "-1", "NaN", "Infinity", "501"])
def test_rejects_impossible_wales(value: str) -> None:
    with pytest.raises(ValidationError, match="wales_per_10cm"):
        make_gauge(wales=value)


@pytest.mark.parametrize("value", ["0", "-1", "NaN", "Infinity", "501"])
def test_rejects_impossible_courses(value: str) -> None:
    with pytest.raises(ValidationError, match="courses_per_10cm"):
        make_gauge(courses=value)


def test_requires_a_source() -> None:
    with pytest.raises(ValidationError, match="source"):
        Gauge.model_validate({"wales_per_10cm": "20", "courses_per_10cm": "28"})


def test_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError, match="wales\n"):
        Gauge.model_validate(
            {
                "wales_per_10cm": "20",
                "courses_per_10cm": "28",
                "source": "user_confirmed",
                "wales": "20",
            }
        )


def test_cannot_be_changed_after_creation() -> None:
    gauge = make_gauge()
    with pytest.raises(ValidationError, match="frozen"):
        gauge.wales_per_10cm = Decimal(30)  # type: ignore[misc]
