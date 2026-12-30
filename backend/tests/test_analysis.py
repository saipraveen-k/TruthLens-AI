import asyncio

import pytest
from samples import REPORT, RUMOUR

from app.services import multilingual
from app.services.emotion_analyzer import EmotionAnalyzer
from app.utils.text import detect_language, find_phrases, split_sentences


def check(client, text, **more):
    response = client.post("/analyze/text", json={"text": text, **more})
    assert response.status_code == 200, response.text
    return response.json()


def test_a_rumour_scores_far_below_a_report(client):
    rumour, report = check(client, RUMOUR), check(client, REPORT)
    assert rumour["credibility_score"] < 40
    assert report["credibility_score"] > 70
    assert report["risk_factors"] == []
    assert report["explanation"]["marked_sentences"] == 0


def test_the_marks_point_at_the_exact_words(client):
    explanation = check(client, RUMOUR)["explanation"]
    marked = {s["text"][m["start"]:m["end"]].lower(): m["type"] for s in explanation["sentences"] for m in s["marks"]}
    assert marked["scientists have found"] == "vague_source"
    assert marked["cures all diseases"] == "absolute_claim"
    assert marked["wake up"] == "hidden_truth"
    assert marked["before it's too late"] == "pressure"
    assert marked["outrageous"] == "loaded_wording"
    assert {f["type"] for f in explanation["flags"]} == set(marked.values())


def test_marks_never_overlap(client):
    for sentence in check(client, RUMOUR)["explanation"]["sentences"]:
        ends = [0] + [m["end"] for m in sentence["marks"]]
        assert all(m["start"] >= end for m, end in zip(sentence["marks"], ends))


def test_it_says_that_rules_and_not_a_model_were_used(client):
    assert check(client, REPORT)["metadata"]["method"] == "rules"


def test_one_topic_word_is_not_a_political_leaning(client):
    text = "The healthcare budget was approved on Monday. The vote was held in the main hall."
    assert check(client, text)["analysis"]["bias"]["political_bias"]["leaning"] == "neutral"


def test_too_little_and_too_much_text_are_refused_with_a_reason(client):
    assert "full sentence" in client.post("/analyze/text", json={"text": "Hi"}).json()["detail"]
    too_long = client.post("/analyze/text", json={"text": "word " * 20000})
    assert too_long.status_code == 400 and "limit" in too_long.json()["detail"]


SPANISH = "El gobierno anunció que la nueva ley entrará en vigor el lunes y que los precios no van a subir para las familias."


def test_another_language_is_not_scored_as_if_it_were_english(client):
    response = client.post("/analyze/text", json={"text": SPANISH})
    assert response.status_code == 400
    assert "Spanish" in response.json()["detail"]


def test_another_language_is_translated_when_translation_is_set_up(client, monkeypatch):
    async def translate(session, text, language):
        assert language == "es"
        return REPORT

    monkeypatch.setattr(multilingual.settings, "google_translate_api_key", "set")
    monkeypatch.setattr(multilingual, "_translate", translate)
    metadata = check(client, SPANISH)["metadata"]
    assert metadata["language"] == "es" and metadata["translated"]


@pytest.mark.parametrize("language, text", [
    ("en", REPORT),
    ("es", SPANISH),
    ("fr", "Le conseil municipal a voté mardi pour la construction du pont, et les travaux sont prévus dans une semaine."),
    ("de", "Der Stadtrat hat am Dienstag für den Bau der Brücke gestimmt, und die Arbeiten werden nicht vor dem Sommer beginnen."),
    ("hi", "नगर परिषद ने मंगलवार को पुल बनाने के पक्ष में मतदान किया।"),
    ("other", "Городской совет проголосовал во вторник за строительство моста."),
])
def test_languages_are_recognised(language, text):
    assert detect_language(text) == language


def test_words_are_matched_whole():
    assert find_phrases("The affair was unfair.", ["fair"]) == []
    assert find_phrases("Two miracles.", ["miracle"]) == ["miracle"]


def test_sentences_keep_their_punctuation():
    assert split_sentences('He said "stop." She left! Why?') == ['He said "stop."', "She left!", "Why?"]


@pytest.mark.parametrize("nested", [True, False])
def test_reads_the_emotion_models_answer(nested):
    answer = [{"label": "anger", "score": 0.91}, {"label": "neutral", "score": 0.09}]
    analyzer = EmotionAnalyzer()
    analyzer.classify = lambda text: [answer] if nested else answer
    emotions = asyncio.run(analyzer.analyze("Everyone is furious."))["emotions"]
    assert (emotions["dominant_emotion"], emotions["confidence"], emotions["method"]) == ("anger", 0.91, "model")
