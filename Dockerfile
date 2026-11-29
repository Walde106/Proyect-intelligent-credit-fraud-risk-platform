FROM python:3.11-slim-bookworm

WORKDIR /app

COPY pyproject.toml requirements-lock.txt ./
COPY src/ ./src/
RUN python -m pip install --no-cache-dir --constraint requirements-lock.txt ".[dev]" \
    && python -m pip check

COPY configs/ ./configs/
COPY tests/ ./tests/
COPY scripts/ ./scripts/
RUN chmod 0644 scripts/check_postgres.py tests/unit/test_bootstrap.py

CMD ["python", "-m", "pytest", "-q"]
