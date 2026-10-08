FROM python:3.12.13-slim-trixie

WORKDIR /app

COPY requirements.txt .

RUN python -m pip install \
  --no-cache-dir \
  --requirement requirements.txt

COPY app ./app

ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1

# TODO(deliverable-1):
# - Create and select a non-root runtime user.
# - Document the Resource Service port.
# - Start Uvicorn on all container interfaces using the assigned port.

RUN useradd --create-home --uid 1001 resourceuser
USER resourceuser

EXPOSE 8001
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]