"""The turn-up and crown closing on the sheet and in the preview."""

import re
from decimal import Decimal

import pytest
from handoff_samples import make_beanie, make_plain_beanie

from handoff.content import build_content
from handoff.grid_image import section_png
from handoff.preview import preview_html
from handoff.texts import TEXTS, Language
from knit_engine.finishing import CrownClosing, Darts, Gathered, Seam
from knit_engine.pattern import BeaniePattern
from knit_engine.validation import ValidationLimits, validate_pattern

FOUR_DARTS = Darts(count=4, height_mm=Decimal(90))


def facts(pattern: BeaniePattern, language: Language = Language.TR) -> dict[str, str]:
    report = validate_pattern(pattern, ValidationLimits())
    return dict(build_content(pattern, report, TEXTS[language]).facts)


def preview(pattern: BeaniePattern) -> str:
    return preview_html(pattern, validate_pattern(pattern, ValidationLimits()), "Düz bere")


def test_turn_up_shows_rows_and_height() -> None:
    assert facts(make_plain_beanie())["Kıvrım"] == "20 sıra, 71,4 mm"
    assert facts(make_plain_beanie(), Language.EN)["Turn-up"] == "20 rows, 71.4 mm"


def test_turn_up_uses_the_gauge_of_each_section() -> None:
    pattern = make_beanie().model_copy(update={"turn_up_rows": 4})

    # 3 cuff rows at 30 per 10 cm and 1 body row at 28 per 10 cm.
    assert facts(pattern)["Kıvrım"] == "4 sıra, 13,6 mm"


def test_no_turn_up_is_stated() -> None:
    assert facts(make_plain_beanie(turn_up_rows=0))["Kıvrım"] == "yok"


@pytest.mark.parametrize(
    ("closing", "turkish", "english"),
    [
        (FOUR_DARTS, "4 pens, 90 mm", "4 darts, 90 mm"),
        (Gathered(), "büzgü", "gathered"),
        (Seam(), "dikiş", "seam"),
        (None, "belirtilmedi", "not stated"),
    ],
)
def test_crown_closing_is_always_shown(
    closing: CrownClosing | None, turkish: str, english: str
) -> None:
    pattern = make_plain_beanie(crown_closing=closing)

    assert facts(pattern)["Tepe kapatma"] == turkish
    assert facts(pattern, Language.EN)["Crown closing"] == english


def test_preview_marks_the_fold_at_the_right_height() -> None:
    html = preview(make_plain_beanie())

    match = re.search(r'class="fold" style="bottom:([\d.]+)px"', html)
    image = re.search(r'<img [^>]*style="width:[\d.]+px;height:([\d.]+)px"', html)
    assert match and image
    assert float(match[1]) / float(image[1]) == pytest.approx(20 / 78, abs=0.001)
    assert "Kıvrım yeri" in html
    assert "açık haliyle" in html


def test_fold_counts_the_gap_between_drawn_sections() -> None:
    html = preview(make_beanie().model_copy(update={"turn_up_rows": 4}))

    fold = re.search(r'class="fold" style="bottom:([\d.]+)px"', html)
    heights = [float(h) for h in re.findall(r'<img [^>]*height:([\d.]+)px"', html)]
    gap = re.search(r"gap: (\d+)px", html)
    assert fold and gap
    _, body, cuff = heights
    assert float(fold[1]) == pytest.approx(cuff + int(gap[1]) + body / 2, abs=0.05)


def test_no_fold_line_without_a_turn_up() -> None:
    assert 'class="fold"' not in preview(make_plain_beanie(turn_up_rows=0))


def test_turn_up_does_not_change_the_stitch_image() -> None:
    folded, flat = make_plain_beanie(), make_plain_beanie(turn_up_rows=0)

    assert section_png(folded.sections[0], folded.palette) == section_png(
        flat.sections[0], flat.palette
    )


def make_double_beanie(turn_up_rows: int = 10) -> BeaniePattern:
    return make_plain_beanie(turn_up_rows=turn_up_rows).model_copy(update={"inner_layer_rows": 39})


def fold_rows(html: str) -> list[int]:
    """Return the fabric row of every line in the drawing."""
    image = re.search(r'<img [^>]*style="width:[\d.]+px;height:([\d.]+)px"', html)
    assert image
    bottoms = re.findall(r'class="fold[^"]*" style="bottom:([\d.]+)px"', html)
    return [round(float(bottom) / float(image[1]) * 78) for bottom in bottoms]


def test_double_beanie_states_its_layers_and_bottom_edge() -> None:
    shown = facts(make_double_beanie())

    assert shown["Kat"] == "çift"
    assert shown["Alt kenar (kat yeri)"] == "kumaşın başından 39 sıra, 139,3 mm"
    assert shown["Kıvrım"] == "10 sıra, 35,7 mm"
    assert facts(make_double_beanie(), Language.EN)["Layers"] == "two"


def test_single_beanie_has_no_fabric_fold() -> None:
    shown = facts(make_plain_beanie())

    assert shown["Kat"] == "tek"
    assert "Alt kenar (kat yeri)" not in shown


def test_double_beanie_is_folded_in_the_middle_of_the_fabric() -> None:
    html = preview(make_double_beanie())

    assert sorted(fold_rows(html)) == [29, 39, 49]
    assert "Alt kenar (kat yeri)" in html
    assert fold_rows(preview(make_double_beanie(turn_up_rows=0))) == [39]


def test_half_a_tenth_of_a_millimetre_rounds_up() -> None:
    pattern = make_plain_beanie(turn_up_rows=0)
    gauge = pattern.sections[0].gauge.model_copy(update={"wales_per_10cm": Decimal(47)})
    section = pattern.sections[0].model_copy(update={"gauge": gauge, "cells": ((0,) * 179,)})
    report = validate_pattern(pattern, ValidationLimits())

    content = build_content(
        pattern.model_copy(update={"sections": (section,)}), report, TEXTS[Language.TR]
    )

    assert content.sections[0][5].startswith("380,9 ×")  # Exactly 380.85 mm before rounding.
