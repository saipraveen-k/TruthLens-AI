import aiohttp

from app.config import settings
from app.utils.text import split_sentences
from app.utils.validators import InputError

NAMES = {"en": "English", "es": "Spanish", "fr": "French", "de": "German", "hi": "Hindi"}
GOOGLE_TRANSLATE = "https://translation.googleapis.com/language/translate/v2"


async def to_english(text: str, language: str) -> str:
    """The word lists and models are English, so other languages are translated first.

    That needs GOOGLE_TRANSLATE_API_KEY, and sends the text to Google Cloud Translation.
    """
    name = NAMES.get(language, "a language other than English")
    if not settings.google_translate_api_key:
        raise InputError(f"This looks like {name}. Only English can be checked here, because translation isn't set up.")
    if language not in NAMES:
        raise InputError("This language isn't supported.")

    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
        parts = [await _translate(session, part, language) for part in _parts(text)]
    return "\n".join(parts)


def _parts(text: str, limit: int = 4000):
    part = ""
    for sentence in split_sentences(text):
        if part and len(part) + len(sentence) > limit:
            yield part
            part = ""
        part = f"{part} {sentence}".strip()
    if part:
        yield part


async def _translate(session: aiohttp.ClientSession, text: str, language: str) -> str:
    body = {"q": text, "source": language, "target": "en", "format": "text"}
    headers = {"X-goog-api-key": settings.google_translate_api_key}
    async with session.post(GOOGLE_TRANSLATE, json=body, headers=headers) as response:
        if response.status != 200:
            raise InputError("The text couldn't be translated. Try again later, or paste an English version.")
        return (await response.json())["data"]["translations"][0]["translatedText"]
