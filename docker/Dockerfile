FROM python:3.9-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    APP_DIR=/app \
    DATA_DIR=/app/data \
    LOGS_DIR=/app/logs \
    CONFIG_DIR=/app/config \
    TZ=Asia/Kolkata

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Create application directories
RUN mkdir -p /app/src /app/data /app/logs /app/config

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY ../src/ /app/src/
COPY ../config/ /app/config/
COPY entrypoint.sh /app/

# Make entrypoint executable
RUN chmod +x /app/entrypoint.sh

# Create data subdirectories
RUN mkdir -p /app/data/tick_data \
             /app/data/greeks_data \
             /app/data/backups \
             /app/logs

# Expose volumes
VOLUME ["/app/data", "/app/logs", "/app/config"]

# Health check
HEALTHCHECK --interval=60s --timeout=10s --start-period=30s --retries=3 \
    CMD python -c "import os; exit(0 if os.path.exists('/app/data/tick_data_health.json') else 1)"

# Set entrypoint
ENTRYPOINT ["/app/entrypoint.sh"]
