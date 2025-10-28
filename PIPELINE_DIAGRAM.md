# Graphiti Request Pipeline - High-Level Diagram

## Overview

Graphiti is a temporally-aware knowledge graph framework with two main request flows:
- **Ingestion Pipeline**: Processes messages and extracts entities/relationships
- **Retrieval Pipeline**: Searches the knowledge graph using hybrid search

---

## System Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        C[External Services/APIs]
    end

    subgraph "API Layer - FastAPI Server"
        IR[POST /messages<br/>Ingestion Router]
        RR[POST /search<br/>Retrieval Router]
        AW[AsyncWorker<br/>Background Queue]
    end

    subgraph "Orchestration Layer"
        GC[Graphiti Core<br/>graphiti.py]
    end

    subgraph "Service Layer"
        LLM[LLM Clients<br/>OpenAI, Claude, Gemini]
        EMB[Embedders<br/>OpenAI, Voyage, Gemini]
        RE[Reranker<br/>Cross-Encoder]
        DRV[Graph Drivers<br/>Neo4j, FalkorDB]
    end

    subgraph "Storage Layer"
        DB[(Knowledge Graph<br/>Database)]
    end

    C -->|POST /messages| IR
    C -->|POST /search| RR
    IR --> AW
    AW --> GC
    RR --> GC
    GC --> LLM
    GC --> EMB
    GC --> RE
    GC --> DRV
    LLM --> DRV
    EMB --> DRV
    RE --> DRV
    DRV --> DB

    style IR fill:#e1f5ff
    style RR fill:#fff4e1
    style DB fill:#e8f5e9
```

---

## Ingestion Pipeline (POST /messages)

**Flow Duration**: 5-12 seconds | **Response**: 202 Accepted (Async)

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI Router
    participant Q as AsyncWorker Queue
    participant G as Graphiti Core
    participant LLM as LLM Service
    participant EMB as Embedder
    participant DB as Database

    C->>API: POST /messages
    Note over C,API: {group_id, messages}
    API->>Q: Add to queue
    API-->>C: 202 Accepted

    Q->>G: Process message

    Note over G,LLM: Step 1: Extract Entities
    G->>LLM: Extract entities from text
    LLM-->>G: EntityNode[]

    Note over G,LLM: Step 2: Deduplicate Entities
    G->>DB: Fetch existing entities
    DB-->>G: Existing entities
    G->>LLM: Resolve duplicates
    LLM-->>G: Final entities + uuid_map

    Note over G,LLM: Step 3: Extract Relationships
    G->>LLM: Extract edges between entities
    LLM-->>G: EntityEdge[]

    Note over G,LLM: Step 4: Validate Edges
    G->>DB: Fetch existing edges
    DB-->>G: Existing edges
    G->>LLM: Validate & resolve conflicts
    LLM-->>G: Final edges + invalidations

    Note over G,LLM: Step 5: Extract Attributes
    G->>LLM: Extract entity attributes
    LLM-->>G: Enriched entities

    Note over G,EMB: Step 6: Generate Embeddings
    G->>EMB: Embed entity names
    EMB-->>G: Name vectors
    G->>EMB: Embed edge facts
    EMB-->>G: Fact vectors

    Note over G,DB: Step 7: Persist to Database
    G->>DB: Save nodes, edges, episodes
    DB-->>G: Success

    Note over G: Background processing complete
```

### Detailed Ingestion Steps

1. **Request Reception** (API Layer)
   - Client sends message with content, timestamp, metadata
   - FastAPI router validates request
   - Task queued in AsyncWorker
   - Returns 202 Accepted immediately

2. **Entity Extraction** (5+ LLM calls)
   - LLM extracts entities from message text
   - LLM deduplicates against existing entities
   - LLM extracts relationships between entities
   - LLM validates edge consistency
   - LLM extracts entity attributes

3. **Embedding Generation**
   - Generate vector embeddings for entity names
   - Generate vector embeddings for relationship facts
   - Typical dimension: 1024 (provider-dependent)

4. **Database Persistence**
   - Create EpisodicNode (message record)
   - Create/update EntityNode (people, places, things)
   - Create EntityEdge (relationships)
   - Link episode to entities via EpisodicEdge

**Key Components Used**: LLM Client (5+ calls), Embedder (multiple vectors), Graph Driver (bulk write)

---

## Retrieval Pipeline (POST /search)

**Flow Duration**: 200ms-3s | **Response**: 200 OK (Sync)

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI Router
    participant G as Graphiti Core
    participant EMB as Embedder
    participant DB as Database
    participant RE as Reranker

    C->>API: POST /search
    Note over C,API: {query, group_ids, max_facts}
    API->>G: Execute search

    Note over G,EMB: Step 1: Embed Query
    G->>EMB: Generate query vector
    EMB-->>G: query_vector

    Note over G,DB: Step 2: Hybrid Search
    par Vector Search
        G->>DB: Semantic similarity search
        DB-->>G: Top-K edges (by similarity)
    and Full-Text Search
        G->>DB: BM25 keyword search
        DB-->>G: Top-K edges (by BM25 score)
    end

    Note over G: Step 3: RRF Fusion
    G->>G: Combine rankings via RRF

    opt Reranking Enabled
        Note over G,RE: Step 4: Rerank Results
        G->>RE: Rerank top results
        RE-->>G: Re-scored results
    end

    Note over G: Step 5: Process Results
    G->>DB: Fetch full edge details
    DB-->>G: Complete edge data

    G-->>API: FactResult[]
    API-->>C: 200 OK + facts
```

### Detailed Retrieval Steps

1. **Query Embedding**
   - Convert user query to vector representation
   - Uses same embedder as ingestion

2. **Hybrid Search** (Parallel Execution)
   - **Strategy 1**: Vector similarity search on entity edge embeddings
   - **Strategy 2**: BM25 full-text search on edge fact text
   - Both searches execute in parallel

3. **Reciprocal Rank Fusion (RRF)**
   - Combines results from multiple search strategies
   - Formula: `score = 1/(k + rank1) + 1/(k + rank2)`
   - Creates unified ranking

4. **Optional Reranking** (if configured)
   - Cross-encoder model re-scores top results
   - More accurate but slower (500-2000ms)
   - Providers: OpenAI, Gemini, BGE

5. **Result Processing**
   - Fetch full edge details from database
   - Filter by temporal validity
   - Apply group_ids filter
   - Limit to max_facts (default: 10)

6. **Response Construction**
   - Convert EntityEdge → FactResult DTO
   - Include temporal metadata (valid_at, invalid_at, created_at)
   - Return 200 OK with facts array

**Key Components Used**: Embedder (1 call), Graph Driver (parallel queries), Reranker (optional)

---

## Component Responsibilities

### API Layer (FastAPI)
- **Ingestion Router** (`server/graph_service/routers/ingest.py`)
  - Validates incoming messages
  - Queues tasks in AsyncWorker
  - Returns 202 Accepted immediately

- **Retrieval Router** (`server/graph_service/routers/retrieve.py`)
  - Validates search queries
  - Executes search synchronously
  - Returns 200 OK with results

### Orchestration Layer
- **Graphiti Core** (`graphiti_core/graphiti.py`)
  - Main orchestrator for all operations
  - Coordinates between LLM, Embedder, Driver
  - Manages entity extraction and deduplication
  - Implements hybrid search logic

### Service Layer
- **LLM Clients** (`graphiti_core/llm_client/`)
  - Extract entities from text
  - Resolve entity duplicates
  - Extract relationships
  - Validate edge consistency
  - Extract entity attributes

- **Embedder Clients** (`graphiti_core/embedder/`)
  - Generate vector embeddings for semantic search
  - Support multiple providers (OpenAI, Voyage, Gemini)

- **Reranker** (`graphiti_core/cross_encoder/`)
  - Re-score search results for better relevance
  - Optional performance/accuracy tradeoff

- **Graph Drivers** (`graphiti_core/driver/`)
  - Execute Cypher queries against graph database
  - Support Neo4j, FalkorDB, Kuzu, Neptune

### Storage Layer
- **Knowledge Graph Database**
  - Stores nodes: EpisodicNode, EntityNode, CommunityNode
  - Stores edges: EntityEdge, EpisodicEdge, CommunityEdge
  - Indexes: Vector indexes, full-text indexes
  - Partitioning: By group_id for multi-tenant isolation

---

## Data Flow Summary

### Ingestion Data Flow
```
Raw Message
    ↓
Episode Creation
    ↓
Entity Extraction (LLM)
    ↓
Entity Deduplication (LLM + DB)
    ↓
Relationship Extraction (LLM)
    ↓
Edge Validation (LLM + DB)
    ↓
Attribute Extraction (LLM)
    ↓
Embedding Generation (Embedder)
    ↓
Database Persistence (Graph Driver)
    ↓
Knowledge Graph
```

### Retrieval Data Flow
```
Search Query
    ↓
Query Embedding (Embedder)
    ↓
Parallel Search:
  ├─ Vector Similarity
  └─ BM25 Full-Text
    ↓
Reciprocal Rank Fusion
    ↓
Optional Reranking (Cross-Encoder)
    ↓
Result Processing & Filtering
    ↓
FactResult[] Response
```

---

## Performance Characteristics

### Ingestion Pipeline
- **Total Time**: 5-12 seconds per message
- **Bottleneck**: LLM API calls (5+ calls)
- **Processing**: Asynchronous (background queue)
- **Scaling**: Sequential per group (prevents dedup conflicts)

**Breakdown**:
- Entity Extraction: 1-3s
- Entity Deduplication: 1-2s
- Edge Extraction: 1-2s
- Edge Resolution: 1-2s
- Attribute Extraction: 0.5-1s
- Embedding Generation: 0.5-1s
- Database Writes: 0.1-0.5s

### Retrieval Pipeline
- **Total Time**: 200ms-3s per query
- **Bottleneck**: Reranking (if enabled)
- **Processing**: Synchronous (immediate response)
- **Scaling**: Parallel search strategies

**Breakdown**:
- Query Embedding: 100-500ms
- Vector Search: 50-200ms
- Full-Text Search: 50-200ms
- RRF Combination: <10ms
- Optional Reranking: 500-2000ms

---

## Temporal Model (Bi-Temporal)

Graphiti tracks both occurrence time and assertion time:

```
Timeline Example:

2024-01-01 10:00 - User meets with Alice
                   ├─ valid_at: 2024-01-01 10:00 (when fact became true)
                   └─ created_at: 2024-01-01 10:05 (when we learned it)

2024-01-15 14:00 - Meeting was cancelled (retroactive)
                   ├─ invalid_at: 2024-01-15 14:00 (fact no longer true)
                   └─ Original edge remains with updated validity
                   └─ New edge created for contradicting fact
```

**Bi-Temporal Tracking**:
1. **Occurrence Time** (valid_at / invalid_at): When fact was true in reality
2. **Assertion Time** (created_at / expired_at): When system knew about fact

---

## Key Design Patterns

1. **Pluggable Architecture**
   - All major components (LLM, Embedder, Driver, Reranker) are swappable
   - Abstract interfaces enable provider flexibility

2. **Asynchronous Ingestion**
   - Non-blocking API responses
   - Background processing queue
   - Sequential processing per group for consistency

3. **Hybrid Search**
   - Combines semantic (vector) and keyword (BM25) search
   - RRF fusion for unified ranking
   - Optional reranking for accuracy

4. **Entity Deduplication**
   - LLM-based entity resolution
   - Prevents duplicate entities in graph
   - Maintains entity UUID mappings

5. **Group Partitioning**
   - Multi-tenant support in single database
   - Isolated searches by group_id
   - Shared embedding infrastructure

---

## Code References

### Main Entry Points
- API Ingestion: `server/graph_service/routers/ingest.py::add_messages()`
- API Retrieval: `server/graph_service/routers/retrieve.py::search_endpoint()`
- Core Orchestrator: `graphiti_core/graphiti.py::Graphiti`
- Entity Extraction: `graphiti_core/utils/maintenance/graph_data_operations.py::extract_nodes()`
- Hybrid Search: `graphiti_core/search/search.py::hybrid_search()`

### Key Configuration
- LLM Clients: `graphiti_core/llm_client/`
- Embedders: `graphiti_core/embedder/`
- Graph Drivers: `graphiti_core/driver/`
- Prompts: `graphiti_core/prompts/`

---

## Environment & Setup

### Required Services
- **Database**: Neo4j 5.26+ or FalkorDB 1.1.2+
- **LLM Provider**: OpenAI (recommended), Claude, Gemini, or Groq
- **Embedding Provider**: OpenAI, Voyage, or Gemini

### Environment Variables
```bash
# Required
OPENAI_API_KEY=your_key_here

# Optional (based on chosen providers)
ANTHROPIC_API_KEY=your_key_here
GOOGLE_API_KEY=your_key_here
GROQ_API_KEY=your_key_here
VOYAGE_API_KEY=your_key_here

# Optional Performance
USE_PARALLEL_RUNTIME=true  # Neo4j Enterprise only
```

### Database Configuration
- **Neo4j**: Default database name is `neo4j`
- **FalkorDB**: Default database name is `default_db`
- Override by passing `database` parameter to driver constructor
