import logging
import os
from typing import Any, Dict

from app.config import settings
from app.utils.text import find_phrases

logger = logging.getLogger(__name__)

CLICKBAIT = [
    "shocking", "unbelievable", "miracle", "breakthrough", "secret", "revealed", "exposed",
    "conspiracy", "cover-up", "scandal", "bombshell", "hoax", "miracle cure", "doctors hate",
]
SENSATIONAL = [
    "amazing", "incredible", "stunning", "mind-blowing", "life-changing", "revolutionary",
    "game-changing", "unprecedented", "cures all", "destroyed",
]
UNCERTAIN = ["allegedly", "supposedly", "rumored", "rumoured", "some say", "many people are saying", "sources claim"]
ATTRIBUTED = [
    "according to", "said in a statement", "told reporters", "a spokesperson", "a spokesman", "a spokeswoman",
    "the report said", "data from", "published in", "court documents", "in an interview", "confirmed",
]


class FakeNewsDetector:
    """Looks for wording that often goes with unreliable articles.

    With fine-tuned weights at BERT_MODEL_PATH and ENABLE_MODELS on, a BERT classifier does this instead.
    Without them it uses word lists: an untrained classifier would only give random answers.
    """

    def __init__(self):
        self.model = None
        self.tokenizer = None

    async def initialize(self):
        if not (settings.enable_models and os.path.exists(settings.bert_model_path)):
            logger.info("No fine-tuned model, so articles are scored by wording rules")
            return
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        name = "bert-base-uncased"
        self.tokenizer = AutoTokenizer.from_pretrained(name)
        self.model = AutoModelForSequenceClassification.from_pretrained(name, num_labels=2)
        self.model.load_state_dict(torch.load(settings.bert_model_path, map_location="cpu", weights_only=True))
        self.model.eval()

    async def analyze(self, text: str) -> Dict[str, Any]:
        features = self._features(text)
        if self.model:
            import torch

            inputs = self.tokenizer(text, truncation=True, max_length=512, return_tensors="pt")
            with torch.no_grad():
                fake = torch.softmax(self.model(**inputs).logits, dim=-1)[0][1].item()
            method, confidence = "model", max(fake, 1 - fake)
        else:
            warning = features["clickbait_score"] * 0.6 + features["sensationalism_score"] * 0.4 + features["uncertainty_score"] * 0.3
            fake = min(0.95, max(0.05, 0.4 + warning * 0.6 - features["attribution_score"] * 0.3))
            method, confidence = "rules", 0.5

        return {
            "prediction": "fake" if fake > 0.6 else "real",
            "fake_probability": round(fake, 3),
            "real_probability": round(1 - fake, 3),
            "confidence": round(confidence, 3),
            "method": method,
            **features,
        }

    def _features(self, text: str) -> Dict[str, float]:
        def score(phrases, enough):
            return round(min(1.0, len(find_phrases(text, phrases)) / enough), 3)

        return {
            "clickbait_score": score(CLICKBAIT, 3),
            "sensationalism_score": score(SENSATIONAL, 3),
            "uncertainty_score": score(UNCERTAIN, 2),
            "attribution_score": score(ATTRIBUTED, 3),
        }
