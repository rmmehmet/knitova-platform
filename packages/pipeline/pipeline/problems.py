"""Readable messages for settings that do not match the schema."""

from collections.abc import Iterator
from typing import Any

from pydantic import ValidationError

from handoff.texts import Language
from pipeline.texts import COMMAND_TEXTS


def setting_problems(error: ValidationError, language: Language) -> Iterator[str]:
    """Describe every wrong setting by its name."""
    texts = COMMAND_TEXTS[language]
    for detail in error.errors():
        name = ".".join(str(part) for part in detail["loc"])
        if detail["type"] in ("missing", "union_tag_not_found"):
            yield texts.missing.format(name=name)
        elif detail["type"] == "extra_forbidden":
            yield texts.unknown.format(name=name)
        else:
            line = texts.invalid.format(name=name, value=str(detail["input"])[:60])
            expected = _expected(detail.get("ctx", {}))
            yield f"{line} ({texts.expected.format(expected=expected)})" if expected else line


def _expected(context: dict[str, Any]) -> str:
    signs = {"expected": "", "expected_tags": "", "gt": "> ", "ge": "≥ ", "lt": "< ", "le": "≤ "}
    return ", ".join(f"{sign}{context[key]}" for key, sign in signs.items() if key in context)
