# TruthLens API

With Docker the API is at `http://localhost:3000/api`, and on the computer that runs it also at `http://localhost:8000`. Interactive docs: http://localhost:8000/docs.

Send and receive JSON. An error looks like `{"detail": "What went wrong"}`. When a field is missing or invalid, the status is 422 and `detail` is a list with a `msg` for each field.

## Check a story

You don't need to sign in. If you do, the result is saved to your history and `article_id` is set.

| Request | Body |
| --- | --- |
| `POST /analyze/text` | `{"text": "...", "title": "optional", "language": "optional: en, hi, es, fr or de"}` |
| `POST /analyze/url` | `{"url": "https://example.com/story"}` |
| `POST /analyze/pdf` | A form with the PDF in `file`, up to 10 MB |

```bash
curl http://localhost:8000/analyze/text \
  -H "Content-Type: application/json" \
  -d '{"text": "Experts say this shocking miracle cure works. The city council voted 7 to 2 on Tuesday, according to its report."}'
```

The answer, shortened:

```json
{
  "article_id": null,
  "credibility_score": 32.57,
  "credibility_level": "Very Low",
  "fake_probability": 67.43,
  "bias_score": "High",
  "emotional_manipulation": "Low",
  "source_reliability": "Unknown",
  "risk_factors": ["Uses clickbait wording"],
  "recommendations": ["Search a fact-checking site for the main claim."],
  "analysis": { "fake_news": {}, "bias": {}, "emotion": {}, "breakdown": {} },
  "explanation": {
    "sentences": [
      {
        "paragraph": 0,
        "text": "Experts say this shocking miracle cure works.",
        "marks": [{ "start": 0, "end": 11, "type": "vague_source" }]
      }
    ],
    "flags": [
      {
        "type": "vague_source",
        "label": "Unnamed source",
        "explanation": "Points to an authority without naming it. Look for the person, the study or a link.",
        "count": 1
      }
    ],
    "sentence_count": 2,
    "marked_sentences": 1
  },
  "source_info": { "title": null },
  "metadata": { "language": "en", "translated": false, "word_count": 20, "method": "rules", "processing_time": 0.027 }
}
```

- `credibility_score` is 0 to 100 and rates how the story is written, not whether it's true. Below 40 is `Very Low`, below 60 `Low`, below 80 `Moderate`, from 80 `High`.
- `fake_probability` is 100 minus that score. It isn't a measured probability.
- `marks` give the position of each marked phrase in the sentence. The types are `loaded_wording`, `vague_source`, `hidden_truth`, `pressure`, `clickbait` and `absolute_claim`.
- For a link, `source_info` also has the author, the date, and the site's rating if it's in the list.
- `metadata.method` is `rules` for word lists and fixed rules, or `model` when a trained model took part.

## Accounts

| Request | Body | Answer |
| --- | --- | --- |
| `POST /auth/register` | `{"name", "email", "password"}`, password of 8 characters or more | `{"access_token", "token_type", "user"}` |
| `POST /auth/login` | `{"email", "password"}` | The same |
| `GET /auth/me` | | Your account |

Send the token with your other requests as `Authorization: Bearer <access_token>`. It works for 24 hours. To sign out, throw it away.

## History

All of these need a token and only show your own checks.

| Request | Answer |
| --- | --- |
| `GET /analyze/history?limit=20&offset=0` | `{"articles": [...], "total": 42}`, newest first |
| `GET /analyze/article/{article_id}` | The full result |
| `DELETE /analyze/article/{article_id}` | 204. Deletes it for good |

## Rated sites

The ratings are the project authors' own estimates.

| Request | Answer |
| --- | --- |
| `GET /sources/?search=bbc&limit=100&offset=0` | The sites, highest rating first |
| `GET /sources/{domain_name}` | One site. Subdomains count as the site itself |
| `GET /sources/top/reliable`, `/sources/top/unreliable` | Rated 70 or more, and 30 or less |
| `GET /sources/stats/overview` | How many there are, by rating and by political leaning |
| `POST /sources/` | Admins only. Adds a site or changes it: `{"domain_name", "reliability_score", "notes", ...}` |

## Limits

Behind nginx, as in Docker, each address can send 10 requests a second, with short bursts of 20 more. Above that the answer is 503. A story can have 50,000 characters.
