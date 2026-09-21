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
# - Document the Reservation Service port.
# - Start Uvicorn on all container interfaces using the assigned port.
