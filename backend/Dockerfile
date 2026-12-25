FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python -m app.ml.train

ENV DATABASE_URL=sqlite:///./data/milestone.db
ENV SCHEDULER_ENABLED=true
EXPOSE 8000

CMD ["sh", "-c", "mkdir -p data && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
