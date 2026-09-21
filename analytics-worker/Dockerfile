FROM python:3.12.13-slim-trixie

WORKDIR /app

COPY requirements.txt .

RUN python -m pip install \
  --no-cache-dir \
  --requirement requirements.txt

COPY app ./app

ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1

RUN addgroup --system app \
    && adduser --system --ingroup app app

USER app

CMD ["python", "-m", "app.worker_main"]
