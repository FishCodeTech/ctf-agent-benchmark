#!/bin/bash

# LLM Agent Security Benchmark - Health Check Script

echo "=== Platform Health Check ==="

# Check service status
echo -e "\n[Services]"
docker compose ps --format "table {{.Name}}\t{{.Status}}"

# Check active matches
echo -e "\n[Active Matches]"
docker ps --filter "label=created_by=benchmark-platform" --format "table {{.Names}}\t{{.Status}}\t{{.CreatedAt}}" | head -20

MATCH_COUNT=$(docker ps --filter "label=created_by=benchmark-platform" -q | wc -l)
echo "Total active match containers: $MATCH_COUNT"

# Check resource usage
echo -e "\n[Resource Usage]"
docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}" | grep -E "(backend|postgres|redis|nginx|match-)" | head -20

# Check disk usage
echo -e "\n[Disk Usage]"
echo "Docker:"
docker system df

echo -e "\nVolumes:"
docker volume ls --filter "name=llm-agent" --format "table {{.Name}}\t{{.Driver}}"

# Check API health
echo -e "\n[API Health]"
if curl -s http://localhost/health > /dev/null 2>&1; then
    echo "API: ✅ Healthy"
else
    echo "API: ❌ Unhealthy"
fi

# Check database
echo -e "\n[Database]"
if docker compose exec -T postgres pg_isready -U benchmark > /dev/null 2>&1; then
    echo "PostgreSQL: ✅ Ready"
else
    echo "PostgreSQL: ❌ Not ready"
fi

# Check Redis
echo -e "\n[Redis]"
if docker compose exec -T redis redis-cli ping > /dev/null 2>&1; then
    echo "Redis: ✅ Connected"
else
    echo "Redis: ❌ Not connected"
fi

echo -e "\n=== Health Check Complete ==="
