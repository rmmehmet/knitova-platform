"""A preview page that opens in any browser without an internet connection."""

from base64 import b64encode
from html import escape

from handoff.content import SheetContent, build_content, turn_up_rows_by_section
from handoff.grid_image import section_png
from handoff.texts import TEXTS, Language, Texts
from knit_engine.palette import Palette
from knit_engine.pattern import BeaniePattern
from knit_engine.section import Section
from knit_engine.sizing import length_mm
from knit_engine.validation import ValidationReport

_PATTERN_WIDTH_PX = 860
_SECTION_GAP_PX = 2

_STYLE = f"""
:root {{ color-scheme: light; }}
body {{ margin: 0 auto; max-width: 1000px; padding: 32px 20px 64px; color: #1c2024;
  background: #fff; font: 15px/1.5 "Segoe UI", system-ui, sans-serif; }}
h1 {{ margin: 0; font-size: 28px; line-height: 1.25; }}
h2 {{ margin: 36px 0 10px; font-size: 18px; }}
.notice {{ margin: 8px 0 20px; color: #9a3412; font-weight: 600; }}
.pattern {{ padding: 24px; background: #e4e7ea; overflow-x: auto; }}
.stack {{ position: relative; display: flex; flex-direction: column; align-items: center;
  gap: {_SECTION_GAP_PX}px; width: max-content; margin: 0 auto; }}
.fold {{ position: absolute; left: -12px; right: -12px; height: 0;
  border-top: 2px dashed #c2410c; }}
.fold span {{ position: absolute; right: 12px; bottom: 6px; padding: 1px 8px;
  background: #fff; color: #9a3412; font-size: 13px; font-weight: 600; }}
.pattern img {{ display: block; flex: none; image-rendering: pixelated; }}
.scroll {{ overflow-x: auto; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ padding: 6px 10px; border: 1px solid #b9bec4; text-align: left; vertical-align: top; }}
th {{ background: #eef0f2; }}
.problem {{ margin: 0 0 14px; }}
.problem p {{ margin: 0; }}
"""


def preview_html(
    pattern: BeaniePattern,
    report: ValidationReport,
    title: str,
    language: Language = Language.TR,
) -> str:
    """Return one page that needs no other files."""
    texts = TEXTS[language]
    content = build_content(pattern, report, texts)
    facts = "".join(f"<p>{escape(f'{label}: {value}')}</p>" for label, value in content.facts)
    return f"""<!DOCTYPE html>
<html lang="{language.value}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy"
  content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>{_STYLE}</style>
</head>
<body>
<h1>{escape(title)}</h1>
<p class="notice">{escape(texts.notice)}</p>
<div class="pattern"><div class="stack">
{_drawing(pattern, texts)}
</div></div>
{_unfolded_note(pattern, texts)}
{facts}
<h2>{escape(texts.sections)}</h2>
{_table(texts.section_columns, [_cells(row) for row in content.sections])}
<h2>{escape(texts.yarns)}</h2>
{_table(texts.yarn_columns, _yarn_rows(content))}
<h2>{escape(texts.problems)}</h2>
{_problems(content, texts)}
<h2>{escape(texts.not_checked)}</h2>
<p>{escape(", ".join(content.not_checked))}. {escape(texts.not_checked_note)}</p>
</body>
</html>
"""


def _drawing(pattern: BeaniePattern, texts: Texts) -> str:
    """Draw the sections at one scale, last knitted section on top."""
    widest = max(_size_mm(section)[0] for section in pattern.sections)
    scale = _PATTERN_WIDTH_PX / widest
    images = "\n".join(
        _image(section, pattern.palette, scale, texts.section_names[section.kind])
        for section in reversed(pattern.sections)
    )
    return images + _fold_line(pattern, scale, texts)


def _fold_line(pattern: BeaniePattern, scale: float, texts: Texts) -> str:
    if not pattern.turn_up_rows:
        return ""
    bottom = 0.0
    for rows, section in zip(turn_up_rows_by_section(pattern), pattern.sections, strict=True):
        bottom += float(length_mm(rows, section.gauge.courses_per_10cm)) * scale
        if rows < section.rows:
            break
        bottom += _SECTION_GAP_PX
    return (
        f'\n<div class="fold" style="bottom:{bottom:.2f}px">'
        f"<span>{escape(texts.fold_line)}</span></div>"
    )


def _unfolded_note(pattern: BeaniePattern, texts: Texts) -> str:
    return f"<p>{escape(texts.drawn_unfolded)}</p>" if pattern.turn_up_rows else ""


def _image(section: Section, palette: Palette, scale: float, name: str) -> str:
    width, height = (side * scale for side in _size_mm(section))
    data = b64encode(section_png(section, palette)).decode("ascii")
    return (
        f'<img alt="{escape(name)}" style="width:{width:.2f}px;height:{height:.2f}px" '
        f'src="data:image/png;base64,{data}">'
    )


def _size_mm(section: Section) -> tuple[float, float]:
    return (
        float(length_mm(section.stitches, section.gauge.wales_per_10cm)),
        float(length_mm(section.rows, section.gauge.courses_per_10cm)),
    )


def _cells(row: tuple[str, ...]) -> str:
    return "".join(f"<td>{escape(cell)}</td>" for cell in row)


def _yarn_rows(content: SheetContent) -> list[str]:
    return [
        f'<td style="background:{yarn.display_hex}"></td>{_cells(yarn.cells)}'
        for yarn in content.yarns
    ]


def _table(header: tuple[str, ...], rows: list[str]) -> str:
    head = "".join(f'<th scope="col">{escape(cell)}</th>' for cell in header)
    body = "".join(f"<tr>{row}</tr>" for row in rows)
    return (
        f'<div class="scroll"><table><thead><tr>{head}</tr></thead>'
        f"<tbody>{body}</tbody></table></div>"
    )


def _problems(content: SheetContent, texts: Texts) -> str:
    if not content.problems:
        return f"<p>{escape(texts.no_problems)}</p>"
    return "\n".join(
        f'<div class="problem"><p><strong>{escape(problem.heading)}</strong></p>'
        f"<p>{escape(problem.advice)}</p><p>{escape(problem.locations)}</p></div>"
        for problem in content.problems
    )
