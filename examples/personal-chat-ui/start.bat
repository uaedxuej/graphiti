@echo off
REM Personal Knowledge Graph Chat - Startup Script for Windows
REM This script helps you get the chat UI running quickly on Windows

echo 🧠 Personal Knowledge Graph Chat UI
echo ====================================
echo.

REM Check if .env exists in root
if not exist "..\..\env" (
    echo ❌ Error: .env file not found in root directory
    echo.
    echo Please create a .env file in the graphiti root directory with:
    echo   OPENAI_API_KEY=your_key_here
    echo   NEO4J_USER=neo4j
    echo   NEO4J_PASSWORD=demodemo
    echo   NEO4J_URI=bolt://localhost:7687
    echo.
    exit /b 1
)

echo ✓ Found .env file

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo ❌ Error: Docker is not running
    echo.
    echo Please start Docker Desktop and try again
    echo.
    exit /b 1
)

echo ✓ Docker is running

REM Check if Neo4j container is running
echo.
echo Checking Neo4j container...
cd ..\..

docker compose ps neo4j | findstr "running" >nul
if errorlevel 1 (
    echo Starting Neo4j container...
    docker compose up neo4j -d
    echo ⏳ Waiting for Neo4j to be ready (15 seconds)...
    timeout /t 15 /nobreak >nul
    echo ✓ Neo4j should be ready
) else (
    echo ✓ Neo4j is already running
)

cd examples\personal-chat-ui

REM Check if dependencies are installed
echo.
echo Checking dependencies...
python -c "import streamlit" 2>nul
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt
) else (
    echo ✓ Dependencies installed
)

echo.
echo ====================================
echo 🚀 Starting Chat UI...
echo ====================================
echo.
echo The chat interface will open in your browser
echo If it doesn't, go to: http://localhost:8501
echo.
echo First time? Click 'Initialize Database' in the sidebar!
echo.
echo Press Ctrl+C to stop the app
echo.

REM Start Streamlit
streamlit run chat_app.py
