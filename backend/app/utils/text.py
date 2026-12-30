"""Small text helpers shared by the analysis services."""
import re
from functools import lru_cache
from typing import Iterable, List


@lru_cache(maxsize=None)
def phrase_pattern(phrase: str) -> re.Pattern:
    # Whole words only: "fair" must not match "affair". A plural still counts.
    return re.compile(rf"(?<!\w){re.escape(phrase)}(?:s|es)?(?!\w)", re.IGNORECASE)


def find_phrases(text: str, phrases: Iterable[str]) -> List[str]:
    """The phrases that appear in the text."""
    return [phrase for phrase in phrases if phrase_pattern(phrase).search(text)]


def split_sentences(text: str) -> List[str]:
    # A closing quote or bracket after the full stop stays with its sentence
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|(?<=[.!?][\"'”’)])\s+|\n+", text) if s.strip()]


# Small words that give a language away. Accents alone don't: most Spanish or French sentences have only one or two.
COMMON_WORDS = {
    "en": "the of and to in is that for it was with as his on be at by had not are but from have they which you were this will",
    "es": "de la que el en y los se del las un por con una su para es al lo como más pero sus le ha este sí porque esta",
    "fr": "de la le et les des en un du une que est pour qui dans par plus pas au sur ne se ce il sont avec cette mais",
    "de": "der die und in den von zu das mit sich des auf für ist im dem nicht ein eine als auch es an werden aus er hat dass",
}


def detect_language(text: str) -> str:
    """'en', 'es', 'fr', 'de', 'hi', or 'other' for text in another script."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return "en"
    if sum("\u0900" <= c <= "\u097f" for c in letters) > len(letters) * 0.3:
        return "hi"
    if sum(ord(c) > 0x24F for c in letters) > len(letters) * 0.3:
        return "other"
    words = re.findall(r"\w+", text.lower())
    counts = {name: sum(w in common for w in words) for name, common in _COMMON.items()}
    best = max(counts, key=counts.get)
    return best if counts[best] > counts["en"] else "en"


_COMMON = {name: frozenset(words.split()) for name, words in COMMON_WORDS.items()}
