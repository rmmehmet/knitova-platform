import re
from decimal import Decimal

import pytest
from pydantic import ValidationError

from knit_engine.gauge import Gauge, ValueSource
from knit_engine.palette import Palette, YarnColor
from knit_engine.pattern import BeaniePattern, Construction
from knit_engine.section import Section, SectionKind, Shaping
from knit_engine.structure import Jacquard, JacquardBack, Plain, Rib, Structure
from machine_engine.shima_trial import (
    TrialSettings,
    Unsupported,
    UnsupportedPatternError,
    program_name,
    trial_files,
)

SETTINGS = TrialSettings(program="TRIAL_X", gauge=12, carrier=3, speed=1, stitch_length=10)
PALETTE = Palette(
    colors=(
        YarnColor(name="Navy", display_hex="#1A2B3C"),
        YarnColor(name="White", display_hex="#FFFFFF"),
    )
)


def section(
    structure: Structure,
    stitches: int = 4,
    rows: int = 2,
    color: int = 0,
    kind: SectionKind = SectionKind.BODY,
    shaping: Shaping | None = None,
) -> Section:
    return Section(
        kind=kind,
        structure=structure,
        gauge=Gauge(
            wales_per_10cm=Decimal(20),
            courses_per_10cm=Decimal(28),
            source=ValueSource.USER_CONFIRMED,
        ),
        cells=((color,) * stitches,) * rows,
        shaping_from_previous=shaping,
    )


def pattern(
    *sections: Section, seam: int = 0, construction: Construction = Construction.FLAT_SEAMED
) -> BeaniePattern:
    return BeaniePattern(
        construction=construction,
        seam_stitches_per_side=seam,
        inner_layer_rows=0,
        palette=PALETTE,
        sections=sections,
    )


def test_rib_followed_by_plain() -> None:
    files = trial_files(
        pattern(section(Rib(knit=1, purl=1), kind=SectionKind.CUFF), section(Plain())), SETTINGS
    )
    assert files.knit_data == (
        "[SHIMA_A52_KNIT_DATA]\nPROGRAM=TRIAL_X\nGAUGE=12G\nWIDTH=4\nCOURSES=4\nCARRIER=3\n"
        "SPEED=1\nSTITCH_LEN=10\nDATA_START\n"
        "C001: F1B2 F1B2 | OPT: Y3 S10 V1\n"
        "C002: F1B2 F1B2 | OPT: Y3 S10 V1\n"
        "C003: F1F1 F1F1 | OPT: Y3 S10 V1\n"
        "C004: F1F1 F1F1 | OPT: Y3 S10 V1\n"
        "DATA_END\n"
    )
    assert files.dot_pattern == (
        "# SHIMA SEIKI SDS-ONE A52 SAMPLE DOT PATTERN\n# GRID: 4x4\n"
        "1 2 1 2\n1 2 1 2\n1 1 1 1\n1 1 1 1\n"
    )


def test_the_rib_continues_into_the_seam() -> None:
    files = trial_files(pattern(section(Rib(knit=2, purl=2), rows=1), seam=1), SETTINGS)
    assert files.dot_pattern.splitlines()[-1] == "2 1 1 2 2 1"


def test_both_files_describe_the_same_stitches_and_every_row() -> None:
    files = trial_files(pattern(section(Rib(knit=3, purl=1), stitches=8, rows=1200)), SETTINGS)
    rows = [line for line in files.knit_data.splitlines() if re.match(r"C\d+:", line)]
    assert (rows[0][:5], rows[-1][:6]) == ("C001:", "C1200:")
    knit = [" ".join(re.findall(r"[FB]([12])", row.split("|")[0])) for row in rows]
    assert knit == files.dot_pattern.splitlines()[2:]


@pytest.mark.parametrize(
    ("unusable", "reason"),
    [
        (pattern(section(Jacquard(back=JacquardBack.FLOATS))), Unsupported.JACQUARD),
        (
            pattern(section(Plain(), kind=SectionKind.CUFF), section(Plain(), color=1)),
            Unsupported.SEVERAL_COLORS,
        ),
        (
            pattern(section(Plain()), construction=Construction.SEAMLESS),
            Unsupported.SEAMLESS,
        ),
        (
            pattern(
                section(Plain()),
                section(
                    Plain(),
                    stitches=2,
                    kind=SectionKind.CROWN,
                    shaping=Shaping(stitch_change=-2, description="narrow"),
                ),
            ),
            Unsupported.SHAPING,
        ),
        (pattern(section(Plain(), stitches=5)), Unsupported.ODD_WIDTH),
    ],
)
def test_what_the_samples_do_not_show_is_refused(
    unusable: BeaniePattern, reason: Unsupported
) -> None:
    with pytest.raises(UnsupportedPatternError) as error:
        trial_files(unusable, SETTINGS)
    assert error.value.reason is reason


@pytest.mark.parametrize(
    "change", [{"program": "no spaces"}, {"program": "A\nB"}, {"carrier": 0}, {"speed": -1}]
)
def test_unusable_settings(change: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        TrialSettings.model_validate(SETTINGS.model_dump() | change)


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Düz bere (kışlık)", "TRIAL_DUZ_BERE_KISLIK"),
        ("İĞNE ../x", "TRIAL_IGNE_X"),
        ("帽子", "TRIAL_DESIGN"),
        ("a" * 80, "TRIAL_" + "A" * 30),
    ],
)
def test_program_names_are_plain(title: str, expected: str) -> None:
    assert program_name(title) == expected
    assert SETTINGS.model_validate(SETTINGS.model_dump() | {"program": expected})
