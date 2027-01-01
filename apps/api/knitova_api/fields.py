"""Field types shared by the requests."""

from typing import Annotated

from pydantic import AfterValidator, BeforeValidator, EmailStr, SecretStr, StringConstraints


def _one_line(text: str) -> str:
    if not text.isprintable():
        raise ValueError("must be one line of plain text")
    return text


def _no_control(text: str) -> str:
    if not text.replace("\n", "").replace("\r", "").replace("\t", "").isprintable():
        raise ValueError("must be plain text")
    return text


def _clean_address(value: object) -> object:
    return value.strip().lower() if isinstance(value, str) else value


def _usable_password(password: SecretStr) -> SecretStr:
    if not 12 <= len(password.get_secret_value()) <= 128:
        raise ValueError("must have 12 to 128 characters")
    return password


Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=120),
    AfterValidator(_one_line),
]
OptionalName = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=120), AfterValidator(_one_line)
]
OptionalText = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=2000), AfterValidator(_no_control)
]
Address = Annotated[EmailStr, BeforeValidator(_clean_address), AfterValidator(str.lower)]
NewPassword = Annotated[SecretStr, AfterValidator(_usable_password)]
