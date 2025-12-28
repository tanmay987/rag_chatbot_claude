"""Shared test fixtures for RAG system tests"""
import pytest
import tempfile
import shutil
from pathlib import Path
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from vector_store import VectorStore, SearchResults
from search_tools import CourseSearchTool, ToolManager
from ai_generator import AIGenerator
from rag_system import RAGSystem
from models import Course, Lesson, CourseChunk
from config import Config

@pytest.fixture
def temp_chroma_path():
    """Create a temporary directory for ChromaDB storage"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)

@pytest.fixture
def test_config(temp_chroma_path):
    """Create a test configuration"""
    config = Config()
    config.CHROMA_PATH = temp_chroma_path
    config.MAX_RESULTS = 5
    # Use a real API key if available for integration tests
    if not config.ANTHROPIC_API_KEY:
        config.ANTHROPIC_API_KEY = "test-key-placeholder"
    return config

@pytest.fixture
def vector_store(temp_chroma_path):
    """Create a VectorStore instance with test data"""
    store = VectorStore(
        chroma_path=temp_chroma_path,
        embedding_model="all-MiniLM-L6-v2",
        max_results=5
    )
    return store

@pytest.fixture
def populated_vector_store(vector_store):
    """Create a VectorStore populated with test course data"""
    # Create test course
    course = Course(
        title="Introduction to Machine Learning",
        instructor="Dr. Jane Smith",
        course_link="https://example.com/ml-course",
        lessons=[
            Lesson(lesson_number=1, title="What is ML?", lesson_link="https://example.com/ml-course/lesson1"),
            Lesson(lesson_number=2, title="Supervised Learning", lesson_link="https://example.com/ml-course/lesson2"),
            Lesson(lesson_number=3, title="Unsupervised Learning", lesson_link="https://example.com/ml-course/lesson3")
        ]
    )

    # Add course metadata
    vector_store.add_course_metadata(course)

    # Create test chunks
    chunks = [
        CourseChunk(
            content="Machine learning is a branch of artificial intelligence that focuses on building systems that can learn from data. ML algorithms identify patterns and make decisions with minimal human intervention.",
            course_title="Introduction to Machine Learning",
            lesson_number=1,
            chunk_index=0
        ),
        CourseChunk(
            content="Supervised learning uses labeled training data to learn the mapping between inputs and outputs. Common algorithms include linear regression, logistic regression, and decision trees.",
            course_title="Introduction to Machine Learning",
            lesson_number=2,
            chunk_index=1
        ),
        CourseChunk(
            content="Unsupervised learning finds hidden patterns in unlabeled data. Clustering algorithms like K-means and hierarchical clustering group similar data points together.",
            course_title="Introduction to Machine Learning",
            lesson_number=3,
            chunk_index=2
        ),
        CourseChunk(
            content="Neural networks are inspired by biological neurons. Deep learning uses multi-layer neural networks to learn complex patterns from large amounts of data.",
            course_title="Introduction to Machine Learning",
            lesson_number=3,
            chunk_index=3
        )
    ]

    # Add content chunks
    vector_store.add_course_content(chunks)

    return vector_store

@pytest.fixture
def search_tool(populated_vector_store):
    """Create a CourseSearchTool with populated data"""
    return CourseSearchTool(populated_vector_store)

@pytest.fixture
def tool_manager(search_tool):
    """Create a ToolManager with registered search tool"""
    manager = ToolManager()
    manager.register_tool(search_tool)
    return manager

@pytest.fixture
def ai_generator(test_config):
    """Create an AIGenerator instance"""
    return AIGenerator(
        api_key=test_config.ANTHROPIC_API_KEY,
        model=test_config.ANTHROPIC_MODEL
    )

@pytest.fixture
def rag_system(test_config):
    """Create a RAGSystem instance with test configuration"""
    return RAGSystem(test_config)

@pytest.fixture
def rag_system_with_data(test_config, populated_vector_store):
    """Create a RAGSystem with populated data"""
    system = RAGSystem(test_config)
    # Replace the vector store with our populated one
    system.vector_store = populated_vector_store
    # Re-initialize the search tool with the populated store
    system.search_tool = CourseSearchTool(populated_vector_store)
    system.tool_manager = ToolManager()
    system.tool_manager.register_tool(system.search_tool)
    return system
