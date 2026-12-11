FROM python:3.13-slim

# uv for fast, locked dependency installs (same approach as Lab 09)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Run as a non-root user
RUN useradd --create-home --uid 1000 appuser
WORKDIR /app

# Dependencies first so this layer is cached until the lock file changes.
# (dev group included so pytest is available for the in-container test command)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY src/ ./src/
COPY data/ ./data/
COPY tests/ ./tests/

# Mount point for results; owned by appuser so a bind mount is writable
RUN mkdir -p /app/output && chown -R appuser:appuser /app
USER appuser

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app" \
    PYTHONUNBUFFERED=1

# Default: run the full pipeline on the bundled sample
ENTRYPOINT ["python", "-m", "src.etl"]
