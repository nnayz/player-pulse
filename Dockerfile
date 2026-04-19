FROM python:3.12.11-slim-bookworm AS builder

# install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY src/ ./src/

# install deps (no dev) into a venv
RUN uv sync --frozen --no-dev


FROM python:3.12.11-slim-bookworm AS final

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# copy venv and source from builder
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src   /app/src
COPY dbt/  ./dbt/
COPY .env.example ./.env.example

RUN mkdir -p /app/data

ENV PATH="/app/.venv/bin:$PATH"
ENV DUCKDB_PATH=/app/data/player_pulse.duckdb

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

CMD ["/app/.venv/bin/streamlit", "run", "src/player_pulse/dashboard/app.py", \
     "--server.port=8501", "--server.address=0.0.0.0"]
