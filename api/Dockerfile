# Shipnotes API. VERSION is baked at build so the running pod truthfully
# reports which build it is — the promotion demo's visible signal.
FROM python:3.12-slim

ARG VERSION=dev
ENV VERSION=${VERSION} \
    PYTHONUNBUFFERED=1

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app

EXPOSE 8000
# uvicorn handles SIGTERM gracefully — in-flight requests finish before exit,
# which is what the chart's rolling update relies on.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
