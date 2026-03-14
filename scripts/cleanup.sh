#!/bin/bash

# LLM Agent Security Benchmark - Cleanup Script

echo "=== Cleaning up stale match resources ==="

# Get current time in seconds
NOW=$(date +%s)

# Maximum age in seconds (2 hours)
MAX_AGE=7200

# Clean up stale match containers
echo -e "\n[Cleaning Containers]"
docker ps -a --filter "label=created_by=benchmark-platform" --format "{{.ID}} {{.CreatedAt}}" | while read ID CREATED; do
    # Parse creation time
    CREATED_TS=$(date -d "$CREATED" +%s 2>/dev/null || date -j -f "%Y-%m-%d %H:%M:%S" "$CREATED" +%s 2>/dev/null || echo "0")
    
    if [ "$CREATED_TS" != "0" ]; then
        AGE=$((NOW - CREATED_TS))
        if [ $AGE -gt $MAX_AGE ]; then
            echo "  Removing stale container: $ID (age: $((AGE/60)) minutes)"
            docker rm -f "$ID" 2>/dev/null
        fi
    fi
done

# Clean up orphaned networks
echo -e "\n[Cleaning Networks]"
docker network prune -f --filter "label=created_by=benchmark-platform" 2>/dev/null

# Clean up orphaned volumes
echo -e "\n[Cleaning Volumes]"
docker volume ls -q --filter "name=logs-" | while read VOL; do
    # Check if volume is in use
    if ! docker ps -q --filter "volume=$VOL" | grep -q .; then
        echo "  Removing orphaned volume: $VOL"
        docker volume rm "$VOL" 2>/dev/null
    fi
done

# Clean up dangling images
echo -e "\n[Cleaning Dangling Images]"
docker image prune -f

# Show cleanup summary
echo -e "\n=== Cleanup Summary ==="
echo "Remaining match containers: $(docker ps --filter 'label=created_by=benchmark-platform' -q | wc -l)"
echo "Remaining match networks: $(docker network ls --filter 'label=created_by=benchmark-platform' -q | wc -l)"

echo -e "\n=== Cleanup Complete ==="
