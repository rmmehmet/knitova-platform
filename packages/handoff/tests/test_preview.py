import re

from handoff_samples import make_beanie, make_palette

from handoff.preview import preview_html
from handoff.texts import Language
from knit_engine.pattern import BeaniePattern
from knit_engine.validation import ValidationLimits, validate_pattern


def render(
    pattern: BeaniePattern, title: str = "Kış beresi", language: Language = Language.TR
) -> str:
    return preview_html(pattern, validate_pattern(pattern, ValidationLimits()), title, language)


def test_preview_states_that_it_is_not_a_machine_program() -> None:
    assert "Teknisyen kontrolü gerekir – makine programı değildir." in render(make_beanie())
    english = render(make_beanie(), language=Language.EN)
    assert "Requires technician review – not a machine program." in english
    assert '<html lang="en">' in english


def test_preview_is_self_contained() -> None:
    html = render(make_beanie())

    assert html.count("data:image/png;base64,") == 3
    assert "<script" not in html
    assert not re.search(r'(src|href)="(?!data:)', html)


def test_names_are_escaped() -> None:
    html = render(make_beanie(make_palette(first="<script>x</script>")), title="<img src=x>")

    assert "<script>" not in html
    assert "<img src=x>" not in html
    assert "&lt;script&gt;" in html


def test_last_knitted_section_is_at_the_top() -> None:
    images = re.findall(r'<img [^>]*alt="([^"]+)"', render(make_beanie()))

    assert images == ["Tepe", "Gövde", "Lastik"]


def test_sections_keep_their_real_proportions() -> None:
    sizes = re.findall(
        r'<img [^>]*style="width:([\d.]+)px;height:([\d.]+)px"', render(make_beanie())
    )
    crown, body, _ = [(float(width), float(height)) for width, height in sizes]

    # 6 and 8 stitches at 20 wales; 2 rows at 28 courses.
    assert abs(crown[0] / body[0] - 6 / 8) < 0.01
    assert abs(body[0] / body[1] - (8 / 20) / (2 / 28)) < 0.05
