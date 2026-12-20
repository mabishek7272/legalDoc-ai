FROM python:3.14-slim

WORKDIR /app

RUN useradd --create-home --uid 1000 appuser

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY worker ./worker

USER appuser

CMD ["python", "-m", "worker.main"]
