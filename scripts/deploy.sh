#!/bin/bash

# Market Data Collector - One-Command Deployment Script

set -e

echo "=========================================="
echo "Market Data Collector - Deployment"
echo "=========================================="

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker is not installed${NC}"
    echo "Install Docker first: https://docs.docker.com/get-docker/"
    exit 1
fi

echo -e "${GREEN}✅ Docker found${NC}"

# Check if credentials.py exists
if [ ! -f "config/credentials.py" ]; then
    echo -e "${YELLOW}⚠️  credentials.py not found${NC}"
    echo "Creating from example..."
    cp config/credentials.py.example config/credentials.py
    echo -e "${RED}❌ Please edit config/credentials.py with your API keys${NC}"
    echo "Then run this script again"
    exit 1
fi

echo -e "${GREEN}✅ credentials.py found${NC}"

# Create data directories
echo "Creating directories..."
mkdir -p data/tick_data data/greeks_data data/backups logs

echo -e "${GREEN}✅ Directories created${NC}"

# Build Docker image
echo "Building Docker image..."
cd docker
docker-compose build

echo -e "${GREEN}✅ Image built${NC}"

# Start container
echo "Starting container..."
docker-compose up -d

echo -e "${GREEN}✅ Container started${NC}"

# Wait for container to be healthy
echo "Waiting for container to be healthy..."
sleep 10

STATUS=$(docker inspect --format='{{.State.Health.Status}}' market-data-collector 2>/dev/null || echo "unknown")

if [ "$STATUS" = "healthy" ] || [ "$STATUS" = "starting" ]; then
    echo -e "${GREEN}✅ Container is running${NC}"
else
    echo -e "${YELLOW}⚠️  Container status: $STATUS${NC}"
    echo "Check logs: docker logs market-data-collector"
fi

echo ""
echo "=========================================="
echo "Deployment Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. View logs: docker logs -f market-data-collector"
echo "2. Check status: docker ps"
echo "3. Install Android app: android-app/releases/TickDataAlerts-v1.0.apk"
echo ""
echo "Data will be collected during market hours (Mon-Fri, 09:15-15:30 IST)"
echo ""
