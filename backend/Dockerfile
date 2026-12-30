FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# "docker build --build-arg REQUIREMENTS=requirements-models.txt" adds the language models (several GB)
ARG REQUIREMENTS=requirements.txt
COPY backend/requirements*.txt ./
RUN pip install --no-cache-dir -r $REQUIREMENTS

RUN useradd --create-home app
COPY backend/ .
USER app

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=6 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
