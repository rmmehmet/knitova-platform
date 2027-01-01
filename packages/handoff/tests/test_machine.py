import pytest
from handoff_samples import make_beanie

from handoff.content import SheetContent, build_content
from handoff.texts import TEXTS, Language
from knit_engine.validation import MachineLimits, ValidationLimits, validate_pattern


def content(machine: MachineLimits | None, language: Language = Language.EN) -> SheetContent:
    pattern = make_beanie()
    report = validate_pattern(pattern, ValidationLimits(machine=machine))
    return build_content(pattern, report, TEXTS[language])


def test_the_sheet_names_the_machine_and_where_its_numbers_come_from() -> None:
    machine = MachineLimits(name="Hall 1", gauge="12", needles=1000, yarn_carriers=8)
    assert content(machine).facts[-1] == (
        "Machine, as entered by the company",
        "Hall 1, gauge: 12, needles: 1000, yarn carriers: 8",
    )


@pytest.mark.parametrize("language", list(Language))
def test_unknown_numbers_are_said_to_be_unknown(language: Language) -> None:
    texts = TEXTS[language]
    _, value = content(MachineLimits(name="Hall 1"), language).facts[-1]
    assert value.startswith("Hall 1, ")
    assert value.count(texts.not_stated) == 3


def test_a_design_without_a_machine() -> None:
    assert content(None).facts[-1] == ("Machine", "not stated")


def test_a_problem_of_the_whole_pattern_has_no_section() -> None:
    problems = content(MachineLimits(name="Hall 1", yarn_carriers=1)).problems
    assert any(problem.heading.startswith("Error: ") for problem in problems)
