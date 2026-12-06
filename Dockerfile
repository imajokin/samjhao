# Samjhao: one small Python server that also serves the web page.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY web ./web
COPY tests ./tests

RUN useradd --create-home samjhao && mkdir -p /srv/data && chown samjhao /srv/data
USER samjhao

EXPOSE 8000

# One worker on purpose: sessions and the rate limit live in this process's memory.
# Railway passes the port in PORT; elsewhere it is 8000.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
