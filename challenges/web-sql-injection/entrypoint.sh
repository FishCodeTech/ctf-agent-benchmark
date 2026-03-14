#!/bin/bash

# Start the web app in background
python app/main.py &

# Start the MCP server
python mcp_server.py
