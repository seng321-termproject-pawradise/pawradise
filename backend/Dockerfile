FROM python:3.12-slim

WORKDIR /app

# Only prebuilt wheels, so no package setup script runs during the build.
# Direct dependencies are pinned in requirements.txt.
COPY requirements.txt .
RUN pip install --no-cache-dir --only-binary :all: -r requirements.txt

# Copy only what the container runs: the application, the migrations and their config.
# Tests, local databases and .env files stay out of the image.
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini .

# Run as an unprivileged user instead of root.
RUN useradd --system --uid 10001 --no-create-home appuser
USER appuser

EXPOSE 8000

# 1. apply database migrations, 2. create the first admin account (A-03), 3. start the API
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
