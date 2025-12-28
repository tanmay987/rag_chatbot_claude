# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

### Running the Application
```bash
# Quick start (from project root)
./run.sh

# Manual start
cd backend
uv run uvicorn app:app --reload --port 8000
```

The application serves at:
- Web Interface: `http://localhost:8000`
- API Documentation: `http://localhost:8000/docs`

### Package Management
```bash
# Install dependencies
uv sync

# Add a new dependency
uv add <package-name>
```

### Environment Setup
Required environment variables in `.env`:
```
ANTHROPIC_API_KEY=your_api_key_here
```

## Architecture Overview

This is a RAG (Retrieval-Augmented Generation) system for querying course materials using ChromaDB vector storage and Claude AI.

### Request Flow
1. User query arrives at FastAPI endpoint (`/api/query`)
2. **RAGSystem** orchestrates the entire pipeline (`backend/rag_system.py`)
3. **AIGenerator** creates Claude API request with tool definitions (`backend/ai_generator.py`)
4. Claude decides whether to use the `search_course_content` tool
5. If tool is used, **CourseSearchTool** queries **VectorStore** (`backend/search_tools.py`, `backend/vector_store.py`)
6. Tool results are passed back to Claude for final response synthesis
7. Response and sources returned to user

### Core Components

**RAGSystem** (`backend/rag_system.py`)
- Main orchestrator connecting all components
- Handles document ingestion and query processing
- Manages tool registration and session state

**VectorStore** (`backend/vector_store.py`)
- Uses ChromaDB with two collections:
  - `course_catalog`: Course metadata (titles, instructors, lesson info)
  - `course_content`: Chunked course content for semantic search
- Implements semantic course name resolution (fuzzy matching)
- Supports filtering by course and lesson number

**AIGenerator** (`backend/ai_generator.py`)
- Manages Claude API interactions with tool calling
- Handles multi-turn tool execution flow
- System prompt emphasizes: concise responses, one search max, no meta-commentary

**DocumentProcessor** (`backend/document_processor.py`)
- Parses structured course documents with expected format:
  ```
  Course Title: [title]
  Course Link: [url]
  Course Instructor: [name]

  Lesson N: [title]
  Lesson Link: [url]
  [content]
  ```
- Creates sentence-based chunks with overlap (800 chars, 100 char overlap)
- Enriches chunks with context (course + lesson info)

**Tool System** (`backend/search_tools.py`)
- Implements Anthropic tool calling pattern
- `CourseSearchTool`: Provides search_course_content to Claude
- `ToolManager`: Registers tools and executes tool calls
- Tracks sources from searches for UI display

**Data Models** (`backend/models.py`)
- `Course`: Contains title (used as unique ID), instructor, lessons
- `Lesson`: Lesson number, title, optional link
- `CourseChunk`: Text chunk with course/lesson metadata for vector storage

### Configuration

All settings in `backend/config.py`:
- Claude model: `claude-sonnet-4-20250514`
- Embedding model: `all-MiniLM-L6-v2` (sentence-transformers)
- Chunk size: 800 chars, overlap: 100 chars
- Max search results: 5
- Conversation history: 2 exchanges

### Document Ingestion

On startup, `app.py` automatically loads documents from `../docs` folder:
- Processes `.txt`, `.pdf`, `.docx` files
- Skips already-indexed courses (checks by title)
- Each course is chunked and stored in ChromaDB

To manually trigger re-indexing:
```python
# In backend
courses, chunks = rag_system.add_course_folder("../docs", clear_existing=True)
```

### Session Management

`backend/session_manager.py` maintains conversation context:
- Each session has unique ID
- Stores last N exchanges (configurable via MAX_HISTORY)
- Context passed to Claude for follow-up questions

## Key Implementation Notes

### ChromaDB Collections
- Course catalog uses titles as IDs for deduplication
- Lesson metadata stored as JSON string in course metadata
- Content chunks use IDs like: `{course_title}_{chunk_index}`

### Tool Calling Pattern
- Claude receives tool definitions on each request
- Tool execution happens in AI generator
- Sources tracked separately and reset after each query

### Frontend Integration
- Static files served from `../frontend` directory
- DevStaticFiles adds no-cache headers for development
- CORS enabled for all origins (development setting)

## File Structure
```
backend/
├── app.py              # FastAPI application & endpoints
├── rag_system.py       # Main orchestrator
├── ai_generator.py     # Claude API integration
├── vector_store.py     # ChromaDB wrapper
├── document_processor.py # Document parsing & chunking
├── search_tools.py     # Tool calling implementation
├── session_manager.py  # Conversation state
├── models.py          # Pydantic data models
└── config.py          # Configuration

frontend/              # Static HTML/CSS/JS
docs/                 # Course materials (auto-indexed)
```
