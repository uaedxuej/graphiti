#!/bin/bash

# Personal Knowledge Graph Chat - Startup Script
# This script helps you get the chat UI running quickly

set -e

echo "🧠 Personal Knowledge Graph Chat UI"
echo "===================================="
echo ""

# Check if .env exists in root
if [ ! -f "../../.env" ]; then
    echo "❌ Error: .env file not found in root directory"
    echo ""
    echo "Please create a .env file in the graphiti root directory with:"
    echo "  OPENAI_API_KEY=your_key_here"
    echo "  NEO4J_USER=neo4j"
    echo "  NEO4J_PASSWORD=demodemo"
    echo "  NEO4J_URI=bolt://localhost:7687"
    echo ""
    exit 1
fi

echo "✓ Found .env file"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Error: Docker is not running"
    echo ""
    echo "Please start Docker Desktop and try again"
    echo ""
    exit 1
fi

echo "✓ Docker is running"

# Check if Neo4j container is running
echo ""
echo "Checking Neo4j container..."
cd ../..

if docker compose ps neo4j | grep -q "running"; then
    echo "✓ Neo4j is already running"
else
    echo "Starting Neo4j container..."
    docker compose up neo4j -d
    echo "⏳ Waiting for Neo4j to be ready (15 seconds)..."
    sleep 15
    echo "✓ Neo4j should be ready"
fi

# Check Neo4j health
if docker compose ps neo4j | grep -q "healthy"; then
    echo "✓ Neo4j is healthy"
else
    echo "⚠️  Neo4j might still be starting up"
    echo "   If the chat app has connection errors, wait a bit and try again"
fi

cd examples/personal-chat-ui

# Check if dependencies are installed
echo ""
echo "Checking dependencies..."
if python -c "import streamlit" 2>/dev/null; then
    echo "✓ Dependencies installed"
else
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

echo ""
echo "===================================="
echo "🚀 Starting Chat UI..."
echo "===================================="
echo ""
echo "The chat interface will open in your browser"
echo "If it doesn't, go to: http://localhost:8501"
echo ""
echo "First time? Click 'Initialize Database' in the sidebar!"
echo ""
echo "Press Ctrl+C to stop the app"
echo ""

# Start Streamlit
streamlit run chat_app.py
