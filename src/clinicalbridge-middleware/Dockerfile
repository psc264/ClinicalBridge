FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Copy application files
COPY pyproject.toml ./
COPY clinicalbridge_middleware ./clinicalbridge_middleware

# Install application dependencies
RUN pip install --no-cache-dir .

# Expose HTTP API and MLLP listener
EXPOSE 8001
EXPOSE 2575

# Start middleware
CMD ["python", "-m", "uvicorn", "clinicalbridge_middleware.main:app", "--host", "0.0.0.0", "--port", "8001"]