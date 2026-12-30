
# Build dependencies in an isolated stage.
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Pin uv to avoid downloading an uncontrolled latest version.
COPY --from=ghcr.io/astral-sh/uv:0.10.0 /uv /uvx /bin/

COPY pyproject.toml uv.lock ./

# Install only runtime dependencies.
RUN uv sync --frozen --no-dev --no-install-project


# ------------------------------------------------------------
# Production runtime image.
# ------------------------------------------------------------

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV VIRTUAL_ENV=/app/.venv
ENV PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Copy the isolated virtual environment from the build stage.
COPY --from=builder /app/.venv /app/.venv

# Copy application source and database migration files.
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./

# Create the directory used by temporary export artifacts.
RUN mkdir -p /app/storage/exports \
    && groupadd --system workflow \
    && useradd --system --gid workflow workflow \
    && chown -R workflow:workflow /app

# Run the API without root privileges.
USER workflow

EXPOSE 8000

# Basic container liveness check.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
