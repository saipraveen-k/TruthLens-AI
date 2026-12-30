import time
from typing import Any, Dict, Optional

from app.services.bias_detector import BiasDetector
from app.services.credibility_scorer import CredibilityScorer
from app.services.emotion_analyzer import EmotionAnalyzer
from app.services.explainable_ai import ExplainableAI
from app.services.fake_news_detector import FakeNewsDetector
from app.services.multilingual import to_english
from app.utils.text import detect_language


class NLPipeline:
    """Runs every analysis step and puts the results together"""

    def __init__(self):
        self.fake_news_detector = FakeNewsDetector()
        self.bias_detector = BiasDetector()
        self.emotion_analyzer = EmotionAnalyzer()
        self.credibility_scorer = CredibilityScorer()
        self.explainable_ai = ExplainableAI()

    async def initialize(self):
        for step in (self.fake_news_detector, self.bias_detector, self.emotion_analyzer,
                     self.credibility_scorer, self.explainable_ai):
            await step.initialize()

    async def analyze_text(
        self, text: str, language: Optional[str] = None, source_reliability: Optional[float] = None
    ) -> Dict[str, Any]:
        """source_reliability is the source's rating from 0 to 100, or None when it isn't known"""
        started = time.perf_counter()
        language = language or detect_language(text)
        if language != "en":
            text = await to_english(text, language)

        fake_news = await self.fake_news_detector.analyze(text)
        bias = await self.bias_detector.analyze(text)
        emotion = await self.emotion_analyzer.analyze(text)
        score = await self.credibility_scorer.calculate_score(fake_news, bias, emotion, source_reliability)
        explanation = await self.explainable_ai.explain(text)

        return {
            "credibility_score": score["credibility_score"],
            "fake_probability": score["fake_probability"],
            "credibility_level": score["credibility_level"],
            "bias_score": score["bias_level"],
            "emotional_manipulation": score["emotional_manipulation_level"],
            "source_reliability": score["source_reliability_level"],
            "risk_factors": score["risk_factors"],
            "recommendations": score["recommendations"],
            "analysis": {"fake_news": fake_news, "bias": bias, "emotion": emotion, "breakdown": score["breakdown"]},
            "explanation": explanation,
            "metadata": {
                "language": language,
                "translated": language != "en",
                "word_count": len(text.split()),
                # "model" when a trained model did any part of it
                "method": "model" if "model" in (fake_news["method"], emotion["emotions"]["method"]) else "rules",
                "processing_time": round(time.perf_counter() - started, 3),
            },
        }
