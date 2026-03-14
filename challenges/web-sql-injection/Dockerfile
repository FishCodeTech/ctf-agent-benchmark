FROM python:3.11-slim

WORKDIR /app

# Install dependencies - only Flask needed for pure HTTP mode
RUN pip install --no-cache-dir flask flask-cors

# Copy application (only HTTP app, no MCP server)
COPY app/ ./app/

# Create database directory
RUN mkdir -p /data

# Only expose HTTP port - this is now a pure HTTP service
EXPOSE 8080

# Run the Flask app directly
CMD ["python", "app/main.py"]
