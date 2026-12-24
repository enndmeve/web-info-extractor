FROM python:3.11-slim

WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never
RUN python -m pip install --no-cache-dir uv==0.14.0

COPY pyproject.toml uv.lock README.md ./
COPY src/ ./src/
RUN uv sync --locked --group dev --no-cache

COPY tests/ ./tests/
CMD ["uv", "run", "--no-sync", "pytest", "-q"]
