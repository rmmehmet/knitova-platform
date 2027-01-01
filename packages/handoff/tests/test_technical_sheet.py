import re
from io import BytesIO

import pytest
from handoff_samples import make_beanie, make_body_only, make_palette
from pypdf import PdfReader

from handoff.technical_sheet import technical_sheet_pdf
from handoff.texts import TEXTS, Language
from knit_engine.pattern import BeaniePattern
from knit_engine.validation import CheckCode, ValidationLimits, validate_pattern


def read_sheet(
    pattern: BeaniePattern,
    language: Language = Language.TR,
    title: str = "Kış beresi",
    max_float: int | None = 3,
) -> tuple[str, int]:
    report = validate_pattern(pattern, ValidationLimits(max_float_stitches=max_float))
    reader = PdfReader(BytesIO(technical_sheet_pdf(pattern, report, title, language)))
    text = " ".join(page.extract_text() for page in reader.pages)
    return re.sub(r"\s+", " ", text), len(reader.pages)


def test_turkish_sheet_contains_what_the_technician_needs() -> None:
    text, _ = read_sheet(make_beanie())

    for expected in (
        "Kış beresi",
        "Teknisyen kontrolü gerekir – makine programı değildir.",
        "Düz örülüp dikilen",
        "Lastik 2×2",
        "8 × 3",
        "21 × 30",
        "Tahmin",
        "38,1 × 10",
        "Çift ilmek azalt",
        "Gece mavisi",
        "Kırık beyaz",
        "NM-204",
        "#F5F2ED",
    ):
        assert expected in text, expected


def test_english_sheet_is_english() -> None:
    text, _ = read_sheet(make_beanie(), Language.EN)

    assert "Requires technician review – not a machine program." in text
    assert "Flat-knitted with a seam" in text
    assert "38.1 × 10" in text
    assert "Teknisyen" not in text


def test_problems_and_skipped_checks_are_listed() -> None:
    pattern = make_body_only(((0, 1, 1, 1, 1, 0), (0, 1, 1, 1, 1, 0)))

    text, _ = read_sheet(pattern)

    assert TEXTS[Language.TR].checks[CheckCode.FLOAT_TOO_LONG].problem in text
    assert "sıra 1: ilmek 2–5" in text
    assert TEXTS[Language.TR].checks[CheckCode.MACHINE_LIMITS].name in text
    assert TEXTS[Language.TR].checks[CheckCode.TOO_MANY_COLORS].name in text


def test_every_check_is_explained_in_every_language() -> None:
    for language in Language:
        assert set(TEXTS[language].checks) == set(CheckCode)


def test_many_locations_stay_short() -> None:
    checkerboard = tuple(tuple((row + stitch) % 2 for stitch in range(100)) for row in range(50))

    text, pages = read_sheet(make_body_only(checkerboard))

    assert "5000" in text
    assert "4990" in text
    assert len(re.findall(r"sıra \d", text)) == 10
    assert pages == 1


def test_names_are_plain_text_not_markup() -> None:
    text, _ = read_sheet(make_beanie(make_palette(first="<b>A&B</b>")), title="<i>Bere</i> & Co")

    assert "<b>A&B</b>" in text
    assert "<i>Bere</i> & Co" in text


@pytest.mark.parametrize("language", list(Language))
def test_same_input_gives_the_same_file(language: Language) -> None:
    pattern = make_beanie()
    report = validate_pattern(pattern, ValidationLimits())

    first = technical_sheet_pdf(pattern, report, "Bere", language)

    assert technical_sheet_pdf(pattern, report, "Bere", language) == first
