import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.bias_detector import BiasDetector


def test_analysis_does_not_use_the_fallback(monkeypatch):
    detector = BiasDetector()

    def fail(text):
        raise AssertionError("analyze() fell back instead of analysing the text")

    monkeypatch.setattr(detector, "_fallback_analysis", fail)
    result = asyncio.run(detector.analyze("You won't BELIEVE this SHOCKING secret about the economy!!!"))
    assert result
