# TruthLens AI

[![CI](https://github.com/saipraveen-k/TruthLens-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/saipraveen-k/TruthLens-AI/actions/workflows/ci.yml)

**See how a news story is trying to persuade you.** Paste a story, a link or a PDF. TruthLens highlights the loaded words, the unnamed sources and the pressure to share, and explains each one in the margin.

![The home page, with a sample story marked up by hand](docs/home.jpg)

![A checked story: highlighted phrases, with a note beside each paragraph](docs/result.jpg)

## What it does

- **Marks the exact words** and says why: loaded wording, unnamed sources, "hidden truth" claims, pressure, clickbait and absolute claims.
- **Scores the writing** from 0 to 100 and shows how the score adds up.
- **Reads text, links and PDFs.** With a Google Cloud Translation key it also checks Hindi, Spanish, French and German stories, in translation.
- **Keeps your history** if you sign in. You can use it without an account.
- **Checks the page you're on** with the [Chrome extension](browser-extension/README.md), and only when you ask it to.

## What it can't do

It doesn't know what happened. A calm, well-written story can be false, and an angry one can be true. The score rates the *writing*, and it hasn't been tested against a set of real and fake articles, so there is no accuracy figure. The ratings of news sites are the authors' own estimates.

## Run it

You need [Docker](https://docs.docker.com/get-docker/). On Windows, use Git Bash.

```bash
git clone https://github.com/saipraveen-k/TruthLens-AI
cd TruthLens-AI
./deploy.sh deploy
```

Open http://localhost:3000. The first run makes a `.env` with random secrets. Running it without Docker, HTTPS and the language models are in [SETUP.md](SETUP.md).

## How it works

```mermaid
flowchart LR
  pages["Pages<br/>React, Tailwind CSS"] --> api
  extension["Chrome extension"] --> api
  api["API<br/>FastAPI"] --> read["Fetch the link,<br/>read the PDF, translate"]
  read --> checks["Wording rules, bias,<br/>emotion, site rating"]
  checks --> score["Score and marks"]
  api --> db[("PostgreSQL")]
```

By default the checks are word lists and fixed rules, so the same text always gets the same score. You can switch on an emotion model and add your own fine-tuned BERT weights ([how](SETUP.md#language-models)).

| Folder | What's in it |
| --- | --- |
| `backend/` | The API and the checks. Tests are in `backend/tests` |
| `frontend/` | The pages |
| `browser-extension/` | The Chrome extension |
| `database/` | Optional indexes and statistics views |
| `nginx/` | HTTPS setup for a server on the internet |

The API is described in [API_DOCS.md](API_DOCS.md). A running server also has interactive docs at http://localhost:8000/docs.

## Contributing

Issues and pull requests are welcome. CI runs the tests on PostgreSQL, builds the pages, and starts the whole app in Docker, with and without HTTPS.

## Team NextGen

K. Sai Praveen, S. Lakshmikanth Sai and P. Reshma. The original project write-up is in [REPORT.md](REPORT.md).

Questions: [GitHub Issues](https://github.com/saipraveen-k/TruthLens-AI/issues), [Discord](https://discord.gg/UMqxHEzq) or Saipraveenkorubilli@gmail.com.

## License

MIT
