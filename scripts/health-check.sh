#!/bin/bash

# Market Data Collector - Health Check Script

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo "=========================================="
echo "Market Data Collector - Health Check"
echo "=========================================="
echo ""

# Check if container exists
if ! docker ps -a | grep -q market-data-collector; then
    echo -e "${RED}❌ Container not found${NC}"
    echo "Run: cd docker && docker-compose up -d"
    exit 1
fi

# Check container status
STATUS=$(docker inspect --format='{{.State.Status}}' market-data-collector)
HEALTH=$(docker inspect --format='{{.State.Health.Status}}' market-data-collector 2>/dev/null || echo "none")

echo -e "${BLUE}Container Status:${NC}"
if [ "$STATUS" = "running" ]; then
    echo -e "  Status: ${GREEN}✅ Running${NC}"
else
    echo -e "  Status: ${RED}❌ $STATUS${NC}"
fi

if [ "$HEALTH" != "none" ]; then
    if [ "$HEALTH" = "healthy" ]; then
        echo -e "  Health: ${GREEN}✅ Healthy${NC}"
    elif [ "$HEALTH" = "starting" ]; then
        echo -e "  Health: ${YELLOW}⏳ Starting${NC}"
    else
        echo -e "  Health: ${RED}❌ $HEALTH${NC}"
    fi
fi

# Check uptime
UPTIME=$(docker inspect --format='{{.State.StartedAt}}' market-data-collector)
echo -e "  Started: $UPTIME"

echo ""

# Check disk usage
echo -e "${BLUE}Disk Usage:${NC}"
DATA_SIZE=$(du -sh data 2>/dev/null | cut -f1 || echo "N/A")
LOGS_SIZE=$(du -sh logs 2>/dev/null | cut -f1 || echo "N/A")
echo "  Data: $DATA_SIZE"
echo "  Logs: $LOGS_SIZE"

echo ""

# Check data files
echo -e "${BLUE}Data Files:${NC}"
TODAY=$(date +%Y%m%d)
TICK_FILES=$(find data/tick_data/$TODAY -name "*.csv" 2>/dev/null | wc -l || echo "0")
GREEKS_DIRS=$(find data/greeks_data -type d -name "*$TODAY*" 2>/dev/null | wc -l || echo "0")
echo "  Tick files today: $TICK_FILES"
echo "  Greeks folders today: $GREEKS_DIRS"

echo ""

# Check recent logs
echo -e "${BLUE}Recent Activity:${NC}"
docker logs market-data-collector --tail 5 2>&1 | sed 's/^/  /'

echo ""

# Check processes
echo -e "${BLUE}Running Processes:${NC}"
SCHEDULER=$(docker exec market-data-collector pgrep -f scheduler.py 2>/dev/null | wc -l || echo "0")
TICK=$(docker exec market-data-collector pgrep -f tick_50_per_data.py 2>/dev/null | wc -l || echo "0")
GREEKS=$(docker exec market-data-collector pgrep -f greeks.py 2>/dev/null | wc -l || echo "0")

if [ "$SCHEDULER" -gt 0 ]; then
    echo -e "  Scheduler: ${GREEN}✅ Running${NC}"
else
    echo -e "  Scheduler: ${RED}❌ Not running${NC}"
fi

if [ "$TICK" -gt 0 ]; then
    echo -e "  Tick Collector: ${GREEN}✅ Running ($TICK)${NC}"
else
    echo -e "  Tick Collector: ${YELLOW}⏸️  Stopped${NC}"
fi

if [ "$GREEKS" -gt 0 ]; then
    echo -e "  Greeks Collector: ${GREEN}✅ Running ($GREEKS)${NC}"
else
    echo -e "  Greeks Collector: ${YELLOW}⏸️  Stopped${NC}"
fi

echo ""

# Check market hours
CURRENT_HOUR=$(TZ=Asia/Kolkata date +%H)
CURRENT_MIN=$(TZ=Asia/Kolkata date +%M)
CURRENT_DAY=$(TZ=Asia/Kolkata date +%u)

echo -e "${BLUE}Market Status:${NC}"
if [ "$CURRENT_DAY" -ge 6 ]; then
    echo -e "  ${YELLOW}⏸️  Weekend - Market Closed${NC}"
elif [ "$CURRENT_HOUR" -lt 9 ] || [ "$CURRENT_HOUR" -eq 9 -a "$CURRENT_MIN" -lt 15 ]; then
    echo -e "  ${YELLOW}⏸️  Before Market Hours${NC}"
elif [ "$CURRENT_HOUR" -gt 15 ] || [ "$CURRENT_HOUR" -eq 15 -a "$CURRENT_MIN" -gt 30 ]; then
    echo -e "  ${YELLOW}⏸️  After Market Hours${NC}"
else
    echo -e "  ${GREEN}✅ Market Open - Collecting Data${NC}"
fi

echo ""
echo "=========================================="
echo "Health Check Complete"
echo "=========================================="
echo ""
echo "Commands:"
echo "  View logs: docker logs -f market-data-collector"
echo "  Restart: docker restart market-data-collector"
echo "  Stop: docker stop market-data-collector"
echo ""
