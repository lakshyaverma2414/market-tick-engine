#!/bin/bash

# Market Data Collector - Backup Script

set -e

# Configuration
BACKUP_DIR="${HOME}/market-data-backups"
DATA_DIR="$(pwd)/data"
CONFIG_DIR="$(pwd)/config"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/backup_${DATE}.tar.gz"
RETENTION_DAYS=7

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "=========================================="
echo "Market Data Collector - Backup"
echo "=========================================="

# Create backup directory
mkdir -p "$BACKUP_DIR"

echo "Backing up data and config..."

# Create backup
tar -czf "$BACKUP_FILE" \
    --exclude='data/tick_data/*.csv' \
    --exclude='logs/*.log' \
    "$DATA_DIR" \
    "$CONFIG_DIR" \
    2>/dev/null || true

if [ -f "$BACKUP_FILE" ]; then
    SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    echo -e "${GREEN}✅ Backup created: $BACKUP_FILE ($SIZE)${NC}"
else
    echo -e "${YELLOW}⚠️  Backup failed${NC}"
    exit 1
fi

# Clean old backups
echo "Cleaning old backups (older than $RETENTION_DAYS days)..."
find "$BACKUP_DIR" -name "backup_*.tar.gz" -mtime +$RETENTION_DAYS -delete

BACKUP_COUNT=$(ls -1 "$BACKUP_DIR"/backup_*.tar.gz 2>/dev/null | wc -l)
echo -e "${GREEN}✅ Total backups: $BACKUP_COUNT${NC}"

echo ""
echo "Backup complete!"
echo "Location: $BACKUP_FILE"
echo ""
