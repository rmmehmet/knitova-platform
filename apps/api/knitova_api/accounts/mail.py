"""Messages to people. No provider is chosen yet, so they are written to a local folder."""

from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from handoff.texts import Language
from knitova_api.config import ROOT, settings

FOLDER = ROOT / "output" / "mail"

type Message = Literal["confirm", "already_registered", "reset"]

_TEXTS: dict[Language, dict[Message, tuple[str, str]]] = {
    Language.EN: {
        "confirm": (
            "Confirm your e-mail address",
            (
                "Open this link within two days to finish your KNITOVA registration:\n{link}\n\n"
                "If you did not register, ignore this message."
            ),
        ),
        "already_registered": (
            "You already have an account",
            (
                "Someone tried to register at KNITOVA with this address, but it already has an"
                " account.\nLog in here:\n{link}\n\nIf this was not you, nothing needs to be done."
            ),
        ),
        "reset": (
            "Set a new password",
            (
                "Open this link within one hour to set a new KNITOVA password:\n{link}\n\n"
                "If you did not ask for this, ignore this message. Your password stays the same."
            ),
        ),
    },
    Language.TR: {
        "confirm": (
            "E-posta adresinizi doğrulayın",
            (
                "KNITOVA kaydınızı bitirmek için iki gün içinde bu bağlantıyı açın:\n{link}\n\n"
                "Kaydı siz yapmadıysanız bu mesajı dikkate almayın."
            ),
        ),
        "already_registered": (
            "Zaten hesabınız var",
            (
                "Bu adresle KNITOVA'ya kayıt olunmak istendi, ama adresin zaten bir hesabı var.\n"
                "Buradan giriş yapın:\n{link}\n\nBunu siz yapmadıysanız bir şey yapmanız gerekmez."
            ),
        ),
        "reset": (
            "Yeni şifre belirleyin",
            (
                "Yeni KNITOVA şifrenizi belirlemek için bir saat içinde bu bağlantıyı açın:\n{link}\n\n"
                "Bunu siz istemediyseniz mesajı dikkate almayın. Şifreniz aynı kalır."
            ),
        ),
    },
}
_PAGES: dict[Message, str] = {
    "confirm": "/verify-email",
    "already_registered": "/login",
    "reset": "/reset-password",
}


def send(address: str, message: Message, language: Language, token: str | None = None) -> None:
    subject, text = _TEXTS[language][message]
    prefix = "/tr" if language is Language.TR else ""
    link = f"{settings().web_url}{prefix}{_PAGES[message]}"
    if token:
        link += f"#token={token}"  # The part after # is never sent to a server or its logs.
    FOLDER.mkdir(parents=True, exist_ok=True)
    name = f"{datetime.now(UTC):%Y%m%d-%H%M%S-%f}-{uuid4().hex[:6]}.txt"
    body = f"To: {address}\nSubject: {subject}\n\n{text.format(link=link)}\n"
    (FOLDER / name).write_text(body, "utf-8")
