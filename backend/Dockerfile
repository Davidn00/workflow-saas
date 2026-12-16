FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Install uv.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Install application dependencies.
COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-dev

# Copy backend source.
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./

# Create private export storage.
RUN mkdir -p /app/storage/exports

EXPOSE 8000

CMD ["uv", "run", "--no-sync", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]