# Personal Knowledge Graph Chat UI

A beautiful, interactive chat interface for your personal knowledge graph powered by Graphiti and Streamlit.

## Features

- 💬 **Chat Interface**: Natural conversation with your knowledge graph
- 💾 **Memory Storage**: Automatically stores conversations as memories
- 🔍 **Smart Search**: Retrieves relevant facts based on your queries
- 📊 **Visual Interface**: Clean, modern UI built with Streamlit
- 🧠 **Context-Aware**: Finds connections in your stored knowledge

## Quick Start

### Prerequisites

- Python 3.10 or higher
- Docker Desktop (running)
- OpenAI API key

### Step 1: Start Neo4j Database

From the root of the graphiti repository:

```bash
# Make sure you have the .env file in the root directory
# It should contain:
# OPENAI_API_KEY=your_key_here
# NEO4J_USER=neo4j
# NEO4J_PASSWORD=demodemo
# NEO4J_PORT=7687

# Start Neo4j container
docker compose up neo4j -d
```

Wait ~10 seconds for Neo4j to fully start up. You can check if it's ready:

```bash
docker compose ps
```

You should see the neo4j container as "healthy".

### Step 2: Install Dependencies

```bash
cd examples/personal-chat-ui

# Option 1: Using uv (recommended)
uv pip install -r requirements.txt

# Option 2: Using pip
pip install -r requirements.txt
```

### Step 3: Run the Chat UI

```bash
streamlit run chat_app.py
```

The app will open automatically in your browser at `http://localhost:8501`

## First-Time Setup

1. **Initialize Database**: Click the "🔧 Initialize Database" button in the sidebar (only needed once)
2. **Start Chatting**: Type messages to store memories and ask questions to retrieve them

## Usage Guide

### Storing Memories

Simply type anything in the chat:
- "I love playing guitar on weekends"
- "My favorite restaurant is Tony's Pizza on Main Street"
- "I have a meeting with Sarah about the project next Tuesday"

All messages are automatically stored in your knowledge graph.

### Searching Knowledge

Ask questions:
- "What are my hobbies?"
- "Where do I like to eat?"
- "What meetings do I have scheduled?"

The system will search your knowledge graph and return relevant facts.

### Quick Actions (Right Sidebar)

- **Add Memory Directly**: Store information without chatting
- **Search Knowledge**: Search without adding to chat history
- **Clear Chat History**: Reset the conversation (doesn't delete stored memories)

## Architecture

```
┌─────────────────┐
│  Streamlit UI   │  ← You interact here
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Graphiti Core  │  ← Processes and stores memories
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Neo4j Database │  ← Stores knowledge graph (Docker)
└─────────────────┘
```

## Configuration

Environment variables (in root `.env` file):

```bash
# Required
OPENAI_API_KEY=sk-proj-...

# Neo4j connection (defaults shown)
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=demodemo
NEO4J_PORT=7687
```

## Troubleshooting

### "Connection refused" error

Make sure Neo4j is running:
```bash
docker compose ps
docker compose logs neo4j
```

If not running:
```bash
docker compose up neo4j -d
```

### "Database not initialized" error

Click the "🔧 Initialize Database" button in the sidebar.

### "OpenAI API error"

Check that your `OPENAI_API_KEY` is set correctly in the `.env` file.

### Neo4j Browser Access

You can view your knowledge graph directly:
1. Open http://localhost:7474
2. Login with neo4j / demodemo
3. Run queries like: `MATCH (n) RETURN n LIMIT 25`

## Stopping the Application

1. Press `Ctrl+C` in the terminal running Streamlit
2. Stop Docker containers:
   ```bash
   docker compose down
   ```

## Tips

- **Start Simple**: Add a few memories first to see how it works
- **Be Specific**: More detailed information creates better knowledge graphs
- **Ask Questions**: The search is semantic, so ask naturally
- **Explore Connections**: The knowledge graph finds relationships automatically

## Advanced Usage

### Custom Search Depth

Adjust "Max search results" in the sidebar to return more or fewer facts.

### Viewing Raw Results

Click the "📚 Retrieved facts" expander to see detailed search results including UUIDs and timestamps.

### Programmatic Access

You can also interact with your knowledge graph programmatically:

```python
from graphiti_core import Graphiti

graphiti = Graphiti("bolt://localhost:7687", "neo4j", "demodemo")

# Search
results = await graphiti.search("your query")

# Add episode
await graphiti.add_episode(
    name="My Episode",
    episode_body="Your content here",
    ...
)
```

## Next Steps

- Check out the [main Graphiti documentation](../../README.md)
- Explore other examples in the `examples/` directory
- Learn about [advanced search configurations](../../graphiti_core/search/search_config_recipes.py)

## License

Copyright 2024, Zep Software, Inc.

Licensed under the Apache License, Version 2.0
