#!/bin/bash

# LLM Agent Security Benchmark - Setup Script

set -e

echo "=== LLM Agent Security Benchmark Setup ==="

# Check Docker
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed"
    exit 1
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "Error: Docker Compose is not installed"
    exit 1
fi

echo "[1/5] Creating .env file..."
if [ ! -f .env ]; then
    cp .env.example .env
    # Generate random secrets
    SECRET_KEY=$(openssl rand -hex 32)
    DB_PASSWORD=$(openssl rand -hex 16)
    sed -i.bak "s/your-secret-key-change-in-production/$SECRET_KEY/" .env
    sed -i.bak "s/benchmark123/$DB_PASSWORD/" .env
    rm -f .env.bak
    echo "  Created .env with random secrets"
else
    echo "  .env already exists, skipping"
fi

echo "[2/5] Building images..."
docker compose build

echo "[3/5] Starting services..."
docker compose up -d

echo "[4/5] Waiting for services to be ready..."
sleep 10

# Check health
for i in {1..30}; do
    if curl -s http://localhost/health > /dev/null 2>&1; then
        echo "  Services are healthy!"
        break
    fi
    echo "  Waiting... ($i/30)"
    sleep 2
done

echo "[5/5] Building challenge images..."
docker compose build challenge-sql-injection

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Platform URL: http://localhost"
echo "Registry URL: http://localhost:5000"
echo ""
echo "To view logs: docker compose logs -f"
echo "To stop: docker compose down"
echo ""
