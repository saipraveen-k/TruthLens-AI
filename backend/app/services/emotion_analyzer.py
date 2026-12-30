import logging
import re
from typing import Any, Dict

from app.config import settings
from app.utils.text import find_phrases, split_sentences

logger = logging.getLogger(__name__)

MODEL_NAME = "j-hartmann/emotion-english-distilroberta-base"

EMOTION_WORDS = {
    "fear": [
        "dangerous", "threat", "crisis", "scary", "terrifying", "horrifying", "deadly", "fatal",
        "catastrophic", "disaster", "panic", "chaos", "collapse", "toxic", "destroy",
    ],
    "anger": [
        "outrageous", "unacceptable", "disgusting", "appalling", "shocking", "infuriating", "enraging", "outrage",
        "furious", "disgraceful", "shameful", "horrible", "terrible", "awful", "corrupt", "betrayed",
    ],
    "joy": [
        "amazing", "wonderful", "fantastic", "incredible", "awesome", "perfect", "brilliant", "outstanding",
        "miracle", "triumph",
    ],
}

TECHNIQUES = {
    "Tells you what to do": r"\byou\s+(must|have to|need to)\b",
    "Claims everyone agrees": r"\beveryone\s+(knows|believes|thinks)\b|\b(no one|nobody)\s+(wants|likes|cares)\b",
    "Claims a hidden truth": r"\bthe\s+(truth|reality)\s+is\b|\b(secret|hidden|covered up)\s+(truth|information)\b"
                             r"|\b(wake up|open your eyes)\b|\bdon['’]?t\s+be\s+(fooled|tricked|deceived)\b",
    "Sets you against a group": r"\b(they|the government|the media)\s+(don['’]?t|won['’]?t|do not|will not)\s+(want|tell|show|let)\b",
    "Rushes you": r"\b(act now|right now|before it['’]?s too late|share this|time is running out|last chance|hurry)\b",
}


class EmotionAnalyzer:
    """Measures emotional wording and the persuasion techniques around it."""

    def __init__(self):
        self.classify = None

    async def initialize(self):
        if not settings.enable_models:
            return
        try:
            from transformers import pipeline

            self.classify = pipeline("text-classification", model=MODEL_NAME, top_k=None, truncation=True, max_length=512)
        except Exception as error:
            logger.warning("The emotion model didn't load, so emotions are scored by word lists: %s", error)

    async def analyze(self, text: str) -> Dict[str, Any]:
        emotions = self._with_model(text) if self.classify else self._with_word_lists(text)
        techniques = [name for name, pattern in TECHNIQUES.items() if re.search(pattern, text, re.IGNORECASE)]

        sentences = split_sentences(text)
        charged = sum(1 for s in sentences if any(find_phrases(s, words) for words in EMOTION_WORDS.values()))
        intensity = charged / max(len(sentences), 1)

        strength = 0.0 if emotions["dominant_emotion"] == "neutral" else emotions["confidence"]
        score = min(1.0, strength * 0.35 + min(1.0, len(techniques) / 2) * 0.35 + intensity * 0.3)
        level = next(
            (name for limit, name in [(0.7, "very_high"), (0.5, "high"), (0.3, "medium"), (0.1, "low")] if score > limit),
            "minimal",
        )
        return {
            "emotions": emotions,
            "manipulation": {"detected_techniques": techniques},
            "intensity": {"intensity_score": round(intensity, 3), "sentence_count": len(sentences)},
            "overall_manipulation_score": round(score, 3),
            "manipulation_level": level,
        }

    def _with_model(self, text: str) -> Dict[str, Any]:
        results = self.classify(text)
        # Some versions of the library wrap the results of a single text in another list
        if results and isinstance(results[0], list):
            results = results[0]
        scores = {r["label"]: round(r["score"], 3) for r in results}
        top = max(scores, key=scores.get)
        return {"dominant_emotion": top, "confidence": scores[top], "emotion_scores": scores, "method": "model"}

    def _with_word_lists(self, text: str) -> Dict[str, Any]:
        # Four different charged words in a short article is a lot; longer articles need more
        enough = max(4.0, len(text.split()) / 60)
        scores = {name: round(min(1.0, len(find_phrases(text, words)) / enough), 3) for name, words in EMOTION_WORDS.items()}
        scores["neutral"] = round(max(0.0, 1 - sum(scores.values())), 3)
        charged = max(EMOTION_WORDS, key=lambda name: scores[name])
        top = charged if scores[charged] >= 0.25 else "neutral"
        return {"dominant_emotion": top, "confidence": scores[top], "emotion_scores": scores, "method": "rules"}
