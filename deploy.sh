#!/bin/bash
# Starts, updates and backs up TruthLens with Docker. Run "./deploy.sh help" for the commands.
set -euo pipefail
cd "$(dirname "$0")"

# "./deploy.sh prod" remembers the HTTPS setup, so later commands use it too
COMPOSE=(docker compose)
[ -f .production ] && COMPOSE+=(-f docker-compose.yml -f docker-compose.prod.yml)

secrets() {
  [ -f .env ] && return
  umask 077
  echo "SECRET_KEY=$(openssl rand -hex 32)" > .env
  echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)" >> .env
  echo "Made .env with new random secrets. Keep a copy: without it the database can't be opened."
}

backup() {
  mkdir -p backups
  local file="backups/truthlens_$(date +%Y%m%d_%H%M%S).sql"
  "${COMPOSE[@]}" exec -T postgres pg_dump -U postgres truthlens_db > "$file" || { rm -f "$file"; echo "The backup failed." >&2; exit 1; }
  echo "Saved $file"
}

start() {
  secrets
  # Nothing to back up on the first run
  if [ -n "$("${COMPOSE[@]}" ps -q postgres 2>/dev/null)" ]; then backup; fi
  "${COMPOSE[@]}" up --build --detach --wait
  "${COMPOSE[@]}" ps
}

case "${1:-help}" in
  deploy) start; echo "TruthLens is at http://localhost:3000" ;;
  prod)
    [ -f nginx/ssl/cert.pem ] && [ -f nginx/ssl/key.pem ] || { echo "Put your certificate in nginx/ssl/cert.pem and nginx/ssl/key.pem first." >&2; exit 1; }
    touch .production
    COMPOSE=(docker compose -f docker-compose.yml -f docker-compose.prod.yml)
    start ;;
  dev) secrets; docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build ;;
  backup) backup ;;
  status) "${COMPOSE[@]}" ps ;;
  logs) "${COMPOSE[@]}" logs --follow ;;
  stop) "${COMPOSE[@]}" down ;;
  help|-h|--help)
    cat <<TEXT
Usage: ./deploy.sh COMMAND

  deploy   build and start, or update to the current code (backs up the database first)
  prod     the same with HTTPS, using nginx/nginx.conf and your certificate
  dev      start with the server reloading when its code changes
  backup   save the database to backups/
  status   show what is running
  logs     follow the logs
  stop     stop everything (the data stays)
TEXT
    ;;
  *) echo "Unknown command: $1. Try ./deploy.sh help" >&2; exit 1 ;;
esac
