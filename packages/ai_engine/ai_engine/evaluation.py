"""Measures how well a language model reads descriptions whose values are known."""

import time
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from ai_engine.proposal import Field, Proposal, RibStructure, propose
from ai_engine.provider import LanguageProvider, ProviderError

Mark = Literal["right", "missed", "wrong"]


@dataclass(frozen=True)
class Example:
    text: str
    expected: Mapping[str, Any]


@dataclass
class Score:
    """`wrong` also counts a proposed value that the description does not state."""

    marks: Counter[Mark] = field(default_factory=Counter[Mark])
    failed: int = 0
    perfect: int = 0
    seconds: list[float] = field(default_factory=list[float])
    notes: list[str] = field(default_factory=list[str])


def measure(examples: Iterable[Example], provider: LanguageProvider) -> Score:
    score = Score()
    for example in examples:
        start = time.perf_counter()
        try:
            found = values(propose(example.text, provider, 1).proposal)
        except ProviderError as error:
            score.failed += 1
            score.notes.append(f"{example.text}\n    no answer: {error}")
            continue
        finally:
            score.seconds.append(time.perf_counter() - start)
        problems = []
        for name in Field:
            wanted, got = example.expected.get(name), found.get(name)
            result = mark(name, wanted, got)
            if result:
                score.marks[result] += 1
            if result in ("missed", "wrong"):
                problems.append(f"{name}: {result}, expected {wanted}, got {got}")
        score.perfect += not problems
        if problems:
            score.notes.append("\n    ".join([example.text, *problems]))
    return score


def mark(name: str, wanted: Any, got: Any) -> Mark | None:
    """None when nothing was stated and nothing was proposed."""
    if got is None:
        return None if wanted is None else "missed"
    if name == Field.COLOR and wanted is not None:
        return "right" if str(wanted).casefold() in str(got).casefold() else "wrong"
    return "right" if wanted == got else "wrong"


def values(proposal: Proposal) -> dict[str, Any]:
    """The proposed values in the short form of the examples."""
    found: dict[str, Any] = {}
    for name in (Field.LAYERS, Field.CONSTRUCTION, Field.WIDTH, Field.HEIGHT, Field.TURN_UP):
        proposed = getattr(proposal, name)
        if proposed:
            found[name] = proposed.value
    if proposal.structure:
        kind = proposal.structure.value
        found[Field.STRUCTURE] = (
            f"rib {kind.knit}x{kind.purl}" if isinstance(kind, RibStructure) else "plain"
        )
    if proposal.color:
        found[Field.COLOR] = proposal.color.name
    if proposal.gauge:
        gauge = proposal.gauge.value
        found[Field.GAUGE] = [gauge.wales_per_10cm, gauge.courses_per_10cm]
    return found
