# Comprehensive RAG Chatbot Project Outline & Functionality

Based on the actual codebase analysis, here's a detailed breakdown:

---

## **1. PROJECT OVERVIEW**

### Purpose
A Retrieval-Augmented Generation (RAG) system that enables intelligent querying of course materials using Claude AI with Anthropic's tool calling pattern and ChromaDB vector storage.

### Technology Stack
- **Backend**: FastAPI (Python)
- **AI Model**: Claude Sonnet 4 (`claude-sonnet-4-20250514`)
- **Vector DB**: ChromaDB (persistent storage)
- **Embeddings**: Sentence Transformers (`all-MiniLM-L6-v2`)
- **Frontend**: Static HTML/CSS/JavaScript

---

## **2. CORE FUNCTIONALITY**

### A. Document Processing System (`document_processor.py`)

**Key Features:**
1. **File Reading**
   - Supports: `.txt`, `.pdf`, `.docx`
   - UTF-8 encoding with fallback error handling
   - Handles encoding issues gracefully

2. **Structured Document Parsing**
   - Extracts course metadata from first 3-4 lines:
     - `Course Title: [title]`
     - `Course Link: [url]`
     - `Course Instructor: [name]`
   - Identifies lesson markers: `Lesson N: [title]`
   - Extracts lesson links: `Lesson Link: [url]`

3. **Intelligent Text Chunking**
   - **Sentence-based chunking**: Splits on sentence boundaries
   - **Smart sentence detection**: Handles abbreviations (Dr., Mr., etc.)
   - **Configurable size**: 800 characters per chunk
   - **Overlap strategy**: 100 character overlap between chunks
   - **Context enrichment**: Adds course/lesson context to chunks
     - First chunks: `"Course [title] Lesson [N] content: [text]"`
     - Subsequent chunks: `"Lesson [N] content: [text]"`

4. **Fallback Handling**
   - If no lessons detected, treats entire document as single content block
   - Uses filename as fallback course title

**Implementation Details:**
- Regex-based parsing for structured formats
- Progressive line processing
- Maintains lesson state during parsing
- Sequential chunk indexing across entire course

---

### B. Vector Storage System (`vector_store.py`)

**Dual Collection Architecture:**

1. **`course_catalog` Collection**
   - Stores: Course metadata (title, instructor, links, lesson info)
   - ID strategy: Course title as unique identifier
   - Lesson metadata: Serialized as JSON string
   - Purpose: Semantic course name resolution

2. **`course_content` Collection**
   - Stores: Text chunks with searchable content
   - ID strategy: `{course_title}_{chunk_index}`
   - Metadata per chunk: course_title, lesson_number, chunk_index
   - Purpose: Content retrieval for queries

**Search Functionality:**

1. **Unified Search Interface** (`search()` method)
   - Parameters:
     - `query`: Text to search for
     - `course_name` (optional): Filter by course
     - `lesson_number` (optional): Filter by specific lesson
     - `limit` (optional): Max results (default: 5)

2. **Semantic Course Resolution** (`_resolve_course_name()`)
   - Uses vector similarity on course catalog
   - Handles fuzzy matching: "intro python" → "Introduction to Python"
   - Returns best matching course title

3. **Dynamic Filtering** (`_build_filter()`)
   - Builds ChromaDB filter conditions
   - Supports: course-only, lesson-only, or combined filters
   - Uses `$and` operator for multiple conditions

4. **Search Results**
   - Returns `SearchResults` dataclass with:
     - documents: List of matching text chunks
     - metadata: Associated course/lesson info
     - distances: Similarity scores
     - error: Optional error message

**Additional Features:**
- `get_course_link()`: Retrieve course URL by title
- `get_lesson_link()`: Retrieve specific lesson URL
- `get_all_courses_metadata()`: Full catalog with parsed lesson info
- `clear_all_data()`: Delete and recreate collections
- `get_existing_course_titles()`: List all indexed courses

---

### C. AI Generation System (`ai_generator.py`)

**Core Capabilities:**

1. **Claude API Integration**
   - Model: Claude Sonnet 4
   - Temperature: 0 (deterministic responses)
   - Max tokens: 800
   - Anthropic SDK for API calls

2. **System Prompt Strategy** (Static, performance-optimized)
   ```
   - Specialized in course materials and educational content
   - Use search tool ONLY for course-specific questions
   - ONE search per query maximum
   - No meta-commentary (don't mention "based on search results")
   - Brief, concise, educational responses
   - Direct answers with examples when helpful
   ```

3. **Conversation Context**
   - Accepts conversation history for multi-turn dialogues
   - Appends history to system prompt dynamically
   - Maintains context across follow-up questions

4. **Tool Calling Flow** (`_handle_tool_execution()`)
   - Detects when Claude requests tool use (`stop_reason == "tool_use"`)
   - Executes tools via `tool_manager`
   - Collects tool results
   - Sends results back to Claude as `tool_result` messages
   - Gets final response after tool execution

5. **Performance Optimizations**
   - Pre-built base API parameters
   - Efficient string operations (avoids unnecessary concatenation)
   - Static system prompt (computed once)

---

### D. Tool System (`search_tools.py`)

**Architecture:**

1. **Abstract Tool Interface**
   - Base class: `Tool(ABC)`
   - Required methods:
     - `get_tool_definition()`: Returns Anthropic tool schema
     - `execute()`: Runs the tool with parameters

2. **CourseSearchTool Implementation**
   - **Tool Name**: `search_course_content`
   - **Description**: "Search course materials with smart course name matching and lesson filtering"
   - **Parameters**:
     - `query` (required): Search text
     - `course_name` (optional): Course filter
     - `lesson_number` (optional): Lesson filter

3. **Search Result Formatting**
   - Header format: `[Course Title - Lesson N]`
   - Includes content chunks with context
   - Tracks sources with titles and links
   - Stores in `last_sources` for UI retrieval

4. **ToolManager Class**
   - **Registration**: `register_tool()` - adds tools to registry
   - **Definitions**: `get_tool_definitions()` - exports for Claude API
   - **Execution**: `execute_tool()` - runs tool by name
   - **Source Tracking**:
     - `get_last_sources()`: Retrieves sources from last search
     - `reset_sources()`: Clears sources after use

**Source Format:**
```python
{
  'title': 'Course Name - Lesson N',
  'link': 'https://...'  # Optional lesson link
}
```

---

### E. Session Management (`session_manager.py`)

**Functionality:**

1. **Session Creation**
   - Auto-incrementing session IDs: `session_1`, `session_2`, etc.
   - Empty message history on creation

2. **Message Storage**
   - Stores `Message` objects with role (user/assistant) and content
   - Supports both individual messages and complete exchanges

3. **History Management**
   - Configurable limit: MAX_HISTORY = 2 exchanges (4 messages)
   - Automatic truncation when limit exceeded
   - Keeps most recent messages

4. **Context Formatting**
   - Returns formatted string for AI context:
     ```
     User: [question]
     Assistant: [response]
     User: [follow-up]
     Assistant: [response]
     ```

5. **Session Operations**
   - `create_session()`: New conversation
   - `add_message()`: Single message
   - `add_exchange()`: Q&A pair
   - `get_conversation_history()`: Formatted context
   - `clear_session()`: Reset history

---

### F. RAG System Orchestrator (`rag_system.py`)

**Central Coordinator:**

1. **Component Initialization**
   - DocumentProcessor (with chunk config)
   - VectorStore (ChromaDB connection)
   - AIGenerator (Claude client)
   - SessionManager (conversation state)
   - ToolManager + CourseSearchTool (search capabilities)

2. **Document Ingestion**

   **`add_course_document()`**:
   - Process single file
   - Extract course + chunks
   - Add to both vector collections
   - Returns course object and chunk count

   **`add_course_folder()`**:
   - Batch process entire directory
   - Supports `.txt`, `.pdf`, `.docx`
   - **Smart deduplication**: Checks existing course titles
   - Optional `clear_existing` flag for fresh rebuild
   - Skips already-indexed courses
   - Returns total courses and chunks added

3. **Query Processing Pipeline** (`query()`)

   **Flow:**
   ```
   User Query
     ↓
   Format prompt
     ↓
   Retrieve conversation history (if session exists)
     ↓
   Pass to AI Generator with tool definitions
     ↓
   Claude decides: use search tool or answer directly
     ↓
   [If tool used] Execute search via ToolManager
     ↓
   Collect tool results
     ↓
   Claude synthesizes final response
     ↓
   Retrieve sources from ToolManager
     ↓
   Update session with Q&A
     ↓
   Return (response, sources)
   ```

4. **Analytics** (`get_course_analytics()`)
   - Total course count
   - List of all course titles
   - Used by `/api/courses` endpoint

---

### G. FastAPI Application (`app.py`)

**API Endpoints:**

1. **POST `/api/query`**
   - **Request**: `{query: str, session_id: Optional[str]}`
   - **Response**: `{answer: str, sources: List, session_id: str}`
   - **Functionality**:
     - Creates session if none provided
     - Processes query through RAG system
     - Returns answer with source citations

2. **GET `/api/courses`**
   - **Response**: `{total_courses: int, course_titles: List[str]}`
   - **Functionality**: Course analytics and catalog info

3. **GET `/` (Static Files)**
   - Serves frontend from `../frontend` directory
   - Custom `DevStaticFiles` middleware adds no-cache headers
   - HTML files served automatically

**Middleware Configuration:**

1. **TrustedHostMiddleware**: Accepts all hosts (proxy support)
2. **CORSMiddleware**:
   - Allow all origins (development mode)
   - All methods and headers
   - Credentials enabled

**Startup Event:**
- Automatically loads documents from `../docs` folder
- Non-blocking: Errors logged but don't crash app
- Skips already-indexed courses (incremental loading)

**Data Models (Pydantic):**
- `Source`: Citation with title and optional link
- `QueryRequest`: User query input
- `QueryResponse`: Answer with sources and session
- `CourseStats`: Course analytics

---

### H. Configuration System (`config.py`)

**Settings (`config.py:8-25`):**
```python
ANTHROPIC_API_KEY: from environment (.env file)
ANTHROPIC_MODEL: "claude-sonnet-4-20250514"
EMBEDDING_MODEL: "all-MiniLM-L6-v2"
CHUNK_SIZE: 800 characters
CHUNK_OVERLAP: 100 characters
MAX_RESULTS: 5 search results
MAX_HISTORY: 2 conversation exchanges (4 messages)
CHROMA_PATH: "./chroma_db"
```

**Environment Variables:**
- Uses `python-dotenv` to load `.env` file
- Required: `ANTHROPIC_API_KEY`

**Dataclass Pattern:**
- Centralized configuration
- Type-safe settings
- Easy to modify and extend

---

### I. Data Models (`models.py`)

**Pydantic Models:**

1. **Lesson**
   - `lesson_number: int` - Sequential number
   - `title: str` - Lesson title
   - `lesson_link: Optional[str]` - URL to lesson

2. **Course**
   - `title: str` - Unique identifier
   - `course_link: Optional[str]` - Course URL
   - `instructor: Optional[str]` - Instructor name
   - `lessons: List[Lesson]` - Ordered lessons

3. **CourseChunk**
   - `content: str` - Text chunk
   - `course_title: str` - Parent course
   - `lesson_number: Optional[int]` - Parent lesson
   - `chunk_index: int` - Position in document

**Benefits:**
- Type validation
- Auto-serialization (JSON)
- IDE autocomplete support
- API schema generation

---

## **3. REQUEST FLOW DIAGRAM**

```
┌─────────────────────────────────────────────────────────────┐
│                    User sends query                          │
│                    POST /api/query                           │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              FastAPI app.py (app.py:62-77)                  │
│  - Create/retrieve session                                   │
│  - Call rag_system.query()                                  │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│           RAGSystem Orchestrator (rag_system.py:102-140)    │
│  - Get conversation history from SessionManager              │
│  - Get tool definitions from ToolManager                     │
│  - Call ai_generator.generate_response()                    │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│          AIGenerator (ai_generator.py:43-87)                │
│  - Build system prompt + history                             │
│  - Call Claude API with tools                                │
│  - Check if Claude requests tool use                         │
└────────────────────────┬────────────────────────────────────┘
                         │
              ┌──────────┴──────────┐
              │                     │
              ▼                     ▼
    ┌─────────────────┐   ┌──────────────────┐
    │   Direct Answer  │   │  Tool Requested  │
    └─────────────────┘   └────────┬─────────┘
                                   │
                                   ▼
           ┌────────────────────────────────────────────┐
           │  Tool Execution (ai_generator.py:89-135)   │
           │  - Execute tool via ToolManager             │
           └────────────┬───────────────────────────────┘
                        │
                        ▼
           ┌────────────────────────────────────────────┐
           │  ToolManager.execute_tool()                 │
           │  (search_tools.py:145-150)                 │
           └────────────┬───────────────────────────────┘
                        │
                        ▼
           ┌────────────────────────────────────────────┐
           │  CourseSearchTool.execute()                 │
           │  (search_tools.py:52-86)                   │
           │  - Call vector_store.search()               │
           └────────────┬───────────────────────────────┘
                        │
                        ▼
           ┌────────────────────────────────────────────┐
           │  VectorStore.search()                       │
           │  (vector_store.py:61-100)                  │
           │  - Resolve course name (if provided)        │
           │  - Build filter                             │
           │  - Query ChromaDB                           │
           │  - Return SearchResults                     │
           └────────────┬───────────────────────────────┘
                        │
                        ▼
           ┌────────────────────────────────────────────┐
           │  Format results + track sources             │
           │  (search_tools.py:88-124)                  │
           └────────────┬───────────────────────────────┘
                        │
                        ▼
           ┌────────────────────────────────────────────┐
           │  Return tool results to Claude              │
           │  Claude synthesizes final response          │
           └────────────┬───────────────────────────────┘
                        │
              ┌─────────┴─────────┐
              │                   │
              ▼                   ▼
┌──────────────────────┐  ┌──────────────────────┐
│  Get sources from    │  │  Update session      │
│  ToolManager         │  │  with Q&A exchange   │
│  (rag_system.py:130) │  │  (rag_system.py:137) │
└──────────┬───────────┘  └──────────┬───────────┘
           │                         │
           └────────┬────────────────┘
                    │
                    ▼
        ┌───────────────────────────┐
        │  Return (answer, sources) │
        │  to FastAPI endpoint      │
        └───────────┬───────────────┘
                    │
                    ▼
        ┌───────────────────────────┐
        │  JSON Response to User    │
        │  {answer, sources,        │
        │   session_id}             │
        └───────────────────────────┘
```

---

## **4. FILE STRUCTURE & LINE REFERENCES**

```
backend/
├── app.py (124 lines)
│   ├── FastAPI setup (1-35)
│   ├── Request/response models (38-58)
│   ├── API endpoints (60-91)
│   ├── Startup event (93-103)
│   └── Static file serving (105-124)
│
├── rag_system.py (147 lines)
│   ├── Component initialization (13-25)
│   ├── Document ingestion (27-100)
│   ├── Query processing (102-140)
│   └── Analytics (142-147)
│
├── ai_generator.py (135 lines)
│   ├── System prompt (8-30)
│   ├── Initialization (32-41)
│   ├── Response generation (43-87)
│   └── Tool execution handler (89-135)
│
├── vector_store.py (267 lines)
│   ├── SearchResults dataclass (8-32)
│   ├── VectorStore initialization (37-59)
│   ├── Search interface (61-100)
│   ├── Course resolution (102-116)
│   ├── Filter building (118-133)
│   ├── Data ingestion (135-180)
│   ├── Data management (182-214)
│   └── Link retrieval (236-267)
│
├── search_tools.py (164 lines)
│   ├── Tool interface (6-17)
│   ├── CourseSearchTool (20-124)
│   └── ToolManager (126-164)
│
├── document_processor.py (260 lines)
│   ├── File reading (13-21)
│   ├── Text chunking (25-91)
│   └── Document processing (97-260)
│
├── session_manager.py (61 lines)
│   ├── Session creation (18-23)
│   ├── Message storage (25-40)
│   ├── History retrieval (42-56)
│   └── Session clearing (58-61)
│
├── models.py (22 lines)
│   ├── Lesson model (4-8)
│   ├── Course model (10-15)
│   └── CourseChunk model (17-22)
│
└── config.py (30 lines)
    └── Configuration dataclass (8-27)
```

---

## **5. KEY IMPLEMENTATION PATTERNS**

### Tool Calling Pattern (Anthropic's Approach)
1. Define tool schema with `input_schema`
2. Pass tools to Claude API with `tool_choice: auto`
3. Claude returns `stop_reason: "tool_use"` when tool needed
4. Execute tool and collect results
5. Send results back as `tool_result` messages
6. Get final response from Claude

### Semantic Search Strategy
1. **Two-stage search**: Course resolution → Content search
2. **Fuzzy matching**: Vector similarity on course titles
3. **Dynamic filtering**: ChromaDB `where` clauses
4. **Context preservation**: Course/lesson metadata in results

### Session State Pattern
1. **Stateless API**: Session ID in request/response
2. **Sliding window**: Keep last N exchanges
3. **Formatted context**: String concatenation for Claude

### Error Handling
1. **Graceful degradation**: Empty results vs errors
2. **User-friendly messages**: "No course found matching..."
3. **Logging**: Print statements for debugging
4. **Try-except**: Wrapped around external API calls

---

## **6. DEVELOPMENT WORKFLOW**

### Quick Start
```bash
./run.sh  # or run.bat on Windows
```

### Manual Start
```bash
cd backend
uv run uvicorn app:app --reload --port 8000
```

### Access Points
- **Web UI**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs (Swagger UI)
- **ReDoc**: http://localhost:8000/redoc

### Environment Setup
Create `.env` file:
```
ANTHROPIC_API_KEY=your_key_here
```

### Package Management
```bash
uv sync              # Install dependencies
uv add package-name  # Add new package
```

---

## **7. USAGE EXAMPLES**

### Example Queries
1. **General question**: "What is machine learning?"
   - Claude answers from knowledge, no search

2. **Course-specific**: "What does the MCP course teach about servers?"
   - Claude searches: `course_name="MCP"`, `query="servers"`
   - Returns content from MCP course

3. **Lesson-specific**: "Explain lesson 2 of the Python course"
   - Claude searches: `course_name="Python"`, `lesson_number=2`
   - Returns only lesson 2 content

4. **Follow-up**: "Tell me more about that"
   - Uses conversation history for context
   - May search again or expand previous answer

---

## **8. TECHNICAL HIGHLIGHTS**

### Performance Optimizations
- **Static system prompt**: Computed once, reused
- **Pre-built API params**: Avoid repeated dictionary construction
- **Sentence-based chunking**: Better semantic boundaries than arbitrary splits
- **Chunk overlap**: Prevents context loss at boundaries
- **Persistent ChromaDB**: Fast startup, no re-indexing

### Scalability Considerations
- **Deduplication**: Prevents duplicate course entries
- **Incremental loading**: Add courses without full rebuild
- **Configurable limits**: MAX_RESULTS, MAX_HISTORY adjustable
- **Collection separation**: Metadata vs content for efficient querying

### Security & Best Practices
- **Environment variables**: API keys not hardcoded
- **CORS**: Configurable for production
- **Type safety**: Pydantic models throughout
- **Error handling**: Graceful failures with user feedback
- **UTF-8 handling**: Robust file encoding detection

---

This comprehensive outline captures the complete architecture, functionality, and implementation details of the RAG chatbot system!
