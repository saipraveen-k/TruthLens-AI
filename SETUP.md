# Setting up TruthLens

- [With Docker](#with-docker)
- [Without Docker](#without-docker)
- [On a server, with HTTPS](#on-a-server-with-https)
- [Settings](#settings)
- [Language models](#language-models)
- [Database](#database)
- [Problems](#problems)

## With Docker

```bash
./deploy.sh deploy
```

This makes `.env` with random secrets if there isn't one, builds everything and starts it. Open http://localhost:3000. Run it again after `git pull` to update; it backs up the database first.

| Command | What it does |
| --- | --- |
| `./deploy.sh deploy` | Build and start, or update |
| `./deploy.sh prod` | The same with HTTPS |
| `./deploy.sh dev` | Start with the server reloading when its code changes |
| `./deploy.sh backup` | Save the database to `backups/` |
| `./deploy.sh status`, `logs`, `stop` | See what runs, follow the logs, stop. Your data stays |

If you'd rather use Docker directly, copy `.env.example` to `.env`, fill in the first two values and run `docker compose up --build -d`.

**Keep a copy of `.env`.** The database only opens with the password it was created with.

## Without Docker

You need Python 3.10 or newer and Node.js 22 or newer.

The server:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env             # then set SECRET_KEY in it
uvicorn app.main:app --reload
```

The pages, in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. The pages expect the server on port 8000.

`backend/.env.example` uses an SQLite file, so there is no database to install. The tests do too: run `pytest tests` in `backend/`.

## On a server, with HTTPS

1. Point your domain at the server.
2. Put your certificate in `nginx/ssl/cert.pem` and its key in `nginx/ssl/key.pem`. [Let's Encrypt](https://letsencrypt.org/getting-started/) gives you both for free (`fullchain.pem` and `privkey.pem`).
3. Replace `example.com` in `nginx/nginx.conf` with your domain, in both places.
4. Run `./deploy.sh prod`.

Only ports 80 and 443 are open to the internet. Renew the certificate before it runs out, copy it to the same place and run `docker compose -f docker-compose.yml -f docker-compose.prod.yml restart nginx`.

## Settings

With Docker, set these in `.env`. Without it, in `backend/.env`.

| Setting | Meaning |
| --- | --- |
| `SECRET_KEY` | Required. Signs people in. At least 32 random characters. Changing it signs everyone out |
| `POSTGRES_PASSWORD` | Docker only, required. Letters and digits |
| `DATABASE_URL` | Without Docker. SQLite or PostgreSQL |
| `CORS_ORIGINS` | Without Docker. Addresses of pages allowed to call the server, separated by commas |
| `GOOGLE_TRANSLATE_API_KEY` | Checks stories in Hindi, Spanish, French and German by translating them. Google charges for this, and gets the text |
| `ENABLE_MODELS` | `true` switches the language models on |
| `BERT_MODEL_PATH` | Without Docker. Where your fine-tuned weights are |

## Language models

They are off by default, because they make the installation several GB larger.

- **Emotion:** [`j-hartmann/emotion-english-distilroberta-base`](https://huggingface.co/j-hartmann/emotion-english-distilroberta-base), about 330 MB, downloaded at the first start.
- **Real or fake:** your own fine-tuned `bert-base-uncased` weights. This repository has none, so the wording rules do this part unless you add them.

With Docker, set `REQUIREMENTS=requirements-models.txt` and `ENABLE_MODELS=true` in `.env` and deploy again. Without it, run `pip install -r requirements-models.txt` and set `ENABLE_MODELS=true` in `backend/.env`.

## Database

The server creates its tables and adds the rated sites when it starts. For faster text search and two statistics views in PostgreSQL:

```bash
docker compose exec -T postgres psql -U postgres truthlens_db < database/init.sql
```

To let someone change the ratings of sites through the API, make their account an admin:

```bash
docker compose exec postgres psql -U postgres truthlens_db -c "UPDATE users SET role = 'admin' WHERE email = 'you@example.com'"
```

To put a backup back into an empty database:

```bash
docker compose exec -T postgres psql -U postgres truthlens_db < backups/truthlens_DATE.sql
```

## Problems

| What you see | What to do |
| --- | --- |
| `SECRET_KEY must be your own random value` | Make one with the command in the message and put it in `.env` |
| `Set POSTGRES_PASSWORD in .env` | Run `./deploy.sh deploy`, or copy `.env.example` to `.env` and fill it in |
| `password authentication failed` | The database was created with another password. Put the old one back in `.env` |
| A port is already in use | Something else uses 3000, 8000, 80 or 443. Stop it, or change the first number under `ports` in the Compose file |
| A link can't be read | Many news sites block automatic reading. Paste the text instead |
