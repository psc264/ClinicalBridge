FROM python:3.13-slim

WORKDIR /app

# Python runtime settings
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install application files
COPY pyproject.toml ./
COPY clinicalbridge_research ./clinicalbridge_research
COPY migrations ./migrations
COPY alembic.ini ./

# Install application dependencies
RUN pip install --no-cache-dir .

# Expose Research API
EXPOSE 8002

# Apply migrations, then start API
CMD ["sh", "-c", "python -m alembic upgrade head && python -m uvicorn clinicalbridge_research.main:app --host 0.0.0.0 --port 8002"]