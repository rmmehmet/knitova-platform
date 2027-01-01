"""Patterns shared by the handoff tests."""

from decimal import Decimal

from knit_engine.finishing import CrownClosing
from knit_engine.gauge import Gauge, ValueSource
from knit_engine.palette import Palette, YarnColor
from knit_engine.pattern import BeaniePattern, Construction
from knit_engine.section import Section, SectionKind, Shaping
from knit_engine.structure import Jacquard, JacquardBack, Plain, Rib

Cells = tuple[tuple[int, ...], ...]


def make_gauge(
    wales: int = 20, courses: int = 28, source: ValueSource = ValueSource.USER_CONFIRMED
) -> Gauge:
    return Gauge(wales_per_10cm=Decimal(wales), courses_per_10cm=Decimal(courses), source=source)


def make_palette(first: str = "Gece mavisi", second: str = "Kırık beyaz") -> Palette:
    return Palette(
        colors=(
            YarnColor(name=first, display_hex="#1A2B3C", yarn_reference="NM-204"),
            YarnColor(name=second, display_hex="#F5F2ED"),
        )
    )


def make_body(cells: Cells, structure: Plain | Jacquard | None = None) -> Section:
    return Section(
        kind=SectionKind.BODY,
        structure=structure or Jacquard(back=JacquardBack.FLOATS),
        gauge=make_gauge(),
        cells=cells,
    )


def make_beanie(palette: Palette | None = None) -> BeaniePattern:
    """A cuff with an estimated gauge, a two-colour body and a narrower crown."""
    return BeaniePattern(
        construction=Construction.FLAT_SEAMED,
        inner_layer_rows=0,
        seam_stitches_per_side=1,
        palette=palette or make_palette(),
        sections=(
            Section(
                kind=SectionKind.CUFF,
                structure=Rib(knit=2, purl=2),
                gauge=make_gauge(wales=21, courses=30, source=ValueSource.ESTIMATED),
                cells=((0,) * 8,) * 3,
            ),
            make_body(((0, 0, 0, 0, 0, 0, 1, 1), (0, 0, 0, 0, 0, 0, 1, 1))),
            Section(
                kind=SectionKind.CROWN,
                structure=Plain(),
                gauge=make_gauge(),
                cells=((0,) * 6,) * 2,
                shaping_from_previous=Shaping(stitch_change=-2, description="Çift ilmek azalt"),
            ),
        ),
    )


def make_body_only(cells: Cells, structure: Plain | Jacquard | None = None) -> BeaniePattern:
    return BeaniePattern(
        construction=Construction.FLAT_SEAMED,
        inner_layer_rows=0,
        palette=make_palette(),
        sections=(make_body(cells, structure),),
    )


def make_plain_beanie(
    turn_up_rows: int = 20, crown_closing: CrownClosing | None = None
) -> BeaniePattern:
    """One colour and one section, like the reference beanies."""
    return BeaniePattern(
        construction=Construction.FLAT_SEAMED,
        inner_layer_rows=0,
        palette=Palette(colors=(YarnColor(name="Koyu yeşil", display_hex="#1F4A45"),)),
        sections=(make_body(((0,) * 100,) * 78, Plain()),),
        turn_up_rows=turn_up_rows,
        crown_closing=crown_closing,
    )
