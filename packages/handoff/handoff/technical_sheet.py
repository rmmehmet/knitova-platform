"""The technical sheet, as a PDF."""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Flowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from handoff.content import SheetContent, build_content
from handoff.texts import TEXTS, Language, Texts
from knit_engine.pattern import BeaniePattern
from knit_engine.validation import ValidationReport

_FONTS = Path(__file__).parent / "fonts"
_REGULAR, _BOLD = "DejaVuSans", "DejaVuSans-Bold"
_INK, _LINE, _SHADE, _ALERT = (HexColor(c) for c in ("#1C2024", "#B9BEC4", "#EEF0F2", "#9A3412"))

_BODY = ParagraphStyle("body", fontName=_REGULAR, fontSize=8.5, leading=12, textColor=_INK)
_STRONG = ParagraphStyle("strong", parent=_BODY, fontName=_BOLD)
_TITLE = ParagraphStyle("title", parent=_STRONG, fontSize=18, leading=24)
_HEADING = ParagraphStyle("heading", parent=_STRONG, fontSize=11, leading=15, spaceBefore=12)
_NOTICE = ParagraphStyle("notice", parent=_STRONG, fontSize=10, leading=14, textColor=_ALERT)

_SECTION_WIDTHS = [mm * width for width in (22, 50, 30, 38, 36, 46, 45)]
_YARN_WIDTHS = [mm * width for width in (18, 80, 35, 60, 35)]


def technical_sheet_pdf(
    pattern: BeaniePattern,
    report: ValidationReport,
    title: str,
    language: Language = Language.TR,
) -> bytes:
    """Return the sheet as PDF bytes. The same input gives the same bytes."""
    for name in (_REGULAR, _BOLD):
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(_FONTS / f"{name}.ttf")))

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=title,
        author="KNITOVA",
        lang=language.value,
        invariant=1,
    )
    texts = TEXTS[language]
    document.build(_story(build_content(pattern, report, texts), title, texts))
    return buffer.getvalue()


def _story(content: SheetContent, title: str, texts: Texts) -> list[Flowable]:
    story: list[Flowable] = [
        _text(title, _TITLE),
        _text(texts.notice, _NOTICE),
        Spacer(1, 3 * mm),
        *(_text(f"{label}: {value}") for label, value in content.facts),
        _text(texts.sections, _HEADING),
        _table(texts.section_columns, content.sections, _SECTION_WIDTHS),
        _text(texts.yarns, _HEADING),
        _yarn_table(content, texts),
        _text(texts.problems, _HEADING),
    ]
    for problem in content.problems:
        lines = [_text(problem.heading, _STRONG), _text(problem.advice)]
        if problem.locations:
            lines.append(_text(problem.locations))
        story.append(KeepTogether([*lines, Spacer(1, 2 * mm)]))
    if not content.problems:
        story.append(_text(texts.no_problems))
    story.append(_text(texts.not_checked, _HEADING))
    story.append(_text(f"{', '.join(content.not_checked)}. {texts.not_checked_note}"))
    return story


def _text(text: str, style: ParagraphStyle = _BODY) -> Paragraph:
    return Paragraph(escape(text), style)


def _table(
    header: tuple[str, ...],
    rows: tuple[tuple[str, ...], ...],
    widths: list[float],
    extra: tuple[tuple[object, ...], ...] = (),
) -> Table:
    cells = [[_text(cell, _STRONG) for cell in header]]
    cells += [[_text(cell) for cell in row] for row in rows]
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), _SHADE),
        ("GRID", (0, 0), (-1, -1), 0.5, _LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        *extra,
    ]
    return Table(cells, colWidths=widths, style=TableStyle(style), repeatRows=1, hAlign="LEFT")


def _yarn_table(content: SheetContent, texts: Texts) -> Table:
    rows = tuple(("", *yarn.cells) for yarn in content.yarns)
    swatches = tuple(
        ("BACKGROUND", (0, row), (0, row), HexColor(yarn.display_hex))
        for row, yarn in enumerate(content.yarns, start=1)
    )
    return _table(texts.yarn_columns, rows, _YARN_WIDTHS, swatches)
