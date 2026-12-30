import re

from app.config import settings


class InputError(ValueError):
    """Something the person sent can't be used. The message is shown to them."""


def clean_text(text: str) -> str:
    """Tidy spaces but keep paragraphs, then check the length."""
    paragraphs = (re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n+", text.replace("\x00", "")))
    text = "\n".join(p for p in paragraphs if p)
    if len(text.split()) < 5:
        raise InputError("Add a little more text. At least one full sentence is needed.")
    if len(text) > settings.max_text_length:
        raise InputError(f"That's too long. The limit is {settings.max_text_length:,} characters.")
    return text
