import re
from collections import Counter
from typing import Any, Dict, List

from app.services.emotion_analyzer import EMOTION_WORDS, TECHNIQUES
from app.services.fake_news_detector import CLICKBAIT, SENSATIONAL
from app.utils.text import phrase_pattern, split_sentences

PEOPLE = r"(?:scientists|experts|researchers|doctors|insiders|officials|sources|critics|studies|research|many people|some)"

# In order: where two overlap, the first one is shown
FLAGS = {
    "hidden_truth": {
        "label": "Hidden-truth claim",
        "explanation": "Says something is being kept from you. Ask what evidence is given, and who else has reported it.",
        "patterns": [TECHNIQUES["Claims a hidden truth"], TECHNIQUES["Sets you against a group"],
                     r"\bcover(?:ed)?[- ]up\b", r"\bmainstream (?:media|narrative)\b"],
    },
    "vague_source": {
        "label": "Unnamed source",
        "explanation": "Points to an authority without naming it. Look for the person, the study or a link.",
        "patterns": [rf"\b{PEOPLE}\s+(?:say|claim|believe|agree|warn|admit|show|prove|confirm|have found|are saying)\b",
                     r"\b(?:it is said|rumou?r has it|allegedly|supposedly)\b"],
    },
    "absolute_claim": {
        "label": "Absolute claim",
        "explanation": "Leaves no room for doubt. Real findings nearly always come with limits.",
        "patterns": [r"\b(?:cures? (?:all|every|any)\s+\w+|100% (?:proven|safe|effective|guaranteed)|guaranteed to|"
                     r"proven once and for all|never fails|always works|completely destroys?)",
                     TECHNIQUES["Claims everyone agrees"]],
    },
    "pressure": {
        "label": "Pressure",
        "explanation": "Pushes you to act or share before you check.",
        "patterns": [TECHNIQUES["Rushes you"], TECHNIQUES["Tells you what to do"]],
    },
    "clickbait": {
        "label": "Clickbait",
        "explanation": "Made to win a click. It teases instead of telling you what happened.",
        "patterns": [r"\b\d+\s+(?:ways|things|reasons|facts|secrets|tricks)\b",
                     r"\byou\s+(?:won['’]?t|will not)\s+(?:believe|imagine|guess)\b",
                     r"\bthis\s+(?:will|would|one)\s+(?:change|transform|trick|simple)\b",
                     r"\bthe\s+(?:secret|real reason)\s+(?:about|behind|to)\b", r"[!?]{2,}"],
        "phrases": CLICKBAIT,
    },
    "loaded_wording": {
        "label": "Loaded wording",
        "explanation": "Tells you how to feel about it. Try reading the sentence without this word.",
        "patterns": [],
        "phrases": SENSATIONAL + [word for words in EMOTION_WORDS.values() for word in words],
    },
}


class ExplainableAI:
    """Marks the exact words that lowered the score, and says why each one is worth checking."""

    async def initialize(self):
        for flag in FLAGS.values():
            flag["compiled"] = [re.compile(p, re.IGNORECASE) for p in flag["patterns"]]
            flag["compiled"] += [phrase_pattern(p) for p in flag.get("phrases", [])]

    async def explain(self, text: str) -> Dict[str, Any]:
        sentences = []
        for number, paragraph in enumerate(text.split("\n")):
            for sentence in split_sentences(paragraph):
                sentences.append({"paragraph": number, "text": sentence, "marks": self._marks(sentence)})

        counts = Counter(mark["type"] for s in sentences for mark in s["marks"])
        return {
            "sentences": sentences,
            "flags": [
                {"type": name, "label": flag["label"], "explanation": flag["explanation"], "count": counts[name]}
                for name, flag in FLAGS.items() if counts[name]
            ],
            "sentence_count": len(sentences),
            "marked_sentences": sum(1 for s in sentences if s["marks"]),
        }

    def _marks(self, sentence: str) -> List[Dict[str, Any]]:
        """Where each flagged phrase starts and ends in the sentence, without overlaps."""
        taken: List[Dict[str, Any]] = []
        for name, flag in FLAGS.items():
            for pattern in flag["compiled"]:
                for match in pattern.finditer(sentence):
                    start, end = match.span()
                    if all(end <= mark["start"] or start >= mark["end"] for mark in taken):
                        taken.append({"start": start, "end": end, "type": name})
        return sorted(taken, key=lambda mark: mark["start"])
