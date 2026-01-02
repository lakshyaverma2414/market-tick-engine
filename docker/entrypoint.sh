#!/bin/bash
set -e

echo "=========================================="
echo "Market Data Collector - Starting"
echo "=========================================="

# Function to log with timestamp
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1"
}

# Validate directories
log "Checking directories..."
for dir in "$DATA_DIR" "$LOGS_DIR" "$CONFIG_DIR"; do
    if [ ! -d "$dir" ]; then
        log "Creating directory: $dir"
        mkdir -p "$dir"
    fi
    log "✅ $dir - OK"
done

# Check write permissions
log "Checking write permissions..."
if ! touch "$DATA_DIR/.test" 2>/dev/null; then
    log "❌ ERROR: Cannot write to $DATA_DIR"
    log "Fix: Ensure volume is mounted with write permissions"
    exit 1
fi
rm -f "$DATA_DIR/.test"
log "✅ Write permission - OK"

# Create subdirectories
log "Creating data subdirectories..."
mkdir -p "$DATA_DIR/tick_data"
mkdir -p "$DATA_DIR/greeks_data"
mkdir -p "$DATA_DIR/backups"
log "✅ Subdirectories created"

# Validate credentials file
log "Validating configuration..."
if [ ! -f "$CONFIG_DIR/credentials.py" ]; then
    log "❌ ERROR: credentials.py not found in $CONFIG_DIR"
    log "Fix: Mount config directory with credentials.py"
    exit 1
fi
log "✅ credentials.py found"

# Check if JWT file exists (optional - will be created by token_manager)
if [ -f "$CONFIG_DIR/jwt.json" ]; then
    log "✅ jwt.json found"
else
    log "⚠️  jwt.json not found - will be created on first token refresh"
fi

# Display configuration
log "Configuration:"
log "  - APP_DIR: $APP_DIR"
log "  - DATA_DIR: $DATA_DIR"
log "  - LOGS_DIR: $LOGS_DIR"
log "  - CONFIG_DIR: $CONFIG_DIR"
log "  - TZ: $TZ"

# Start scheduler
log "=========================================="
log "🚀 Starting Market Data Scheduler"
log "=========================================="

exec python /app/src/scheduler.py
