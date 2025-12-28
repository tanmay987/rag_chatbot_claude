"""Tests for CourseSearchTool and ToolManager"""
import pytest
from search_tools import CourseSearchTool, ToolManager
from vector_store import SearchResults

class TestCourseSearchTool:
    """Tests for CourseSearchTool.execute method"""

    def test_basic_search_returns_results(self, search_tool):
        """Test that a basic search returns formatted results"""
        result = search_tool.execute(query="What is machine learning?")

        # Should return a string result
        assert isinstance(result, str)
        # Should contain course context
        assert "Introduction to Machine Learning" in result
        # Should contain relevant content
        assert "artificial intelligence" in result.lower() or "machine learning" in result.lower()
        # Result should not be an error message
        assert not result.startswith("No relevant content")
        assert "error" not in result.lower()

    def test_search_with_course_filter(self, search_tool):
        """Test search with course name filter"""
        # Full course name
        result = search_tool.execute(
            query="supervised learning",
            course_name="Introduction to Machine Learning"
        )

        assert isinstance(result, str)
        assert "Introduction to Machine Learning" in result
        assert "supervised" in result.lower()

    def test_search_with_partial_course_name(self, search_tool):
        """Test search with partial course name (fuzzy matching)"""
        result = search_tool.execute(
            query="neural networks",
            course_name="Machine Learning"  # Partial name
        )

        assert isinstance(result, str)
        # Should still find the course
        assert "Introduction to Machine Learning" in result

    def test_search_with_lesson_filter(self, search_tool):
        """Test search with lesson number filter"""
        result = search_tool.execute(
            query="learning",
            lesson_number=2
        )

        assert isinstance(result, str)
        assert "Lesson 2" in result
        assert "supervised" in result.lower()

    def test_search_with_course_and_lesson_filter(self, search_tool):
        """Test search with both course and lesson filters"""
        result = search_tool.execute(
            query="clustering",
            course_name="Introduction to Machine Learning",
            lesson_number=3
        )

        assert isinstance(result, str)
        assert "Introduction to Machine Learning" in result
        assert "Lesson 3" in result
        assert "clustering" in result.lower()

    def test_search_no_results(self, search_tool):
        """Test search that returns no results"""
        result = search_tool.execute(query="quantum computing blockchain cryptocurrency")

        assert isinstance(result, str)
        assert "No relevant content found" in result

    def test_search_nonexistent_course(self, search_tool):
        """Test search with non-existent course name"""
        result = search_tool.execute(
            query="test query",
            course_name="Nonexistent Course Name"
        )

        assert isinstance(result, str)
        assert "No course found matching" in result

    def test_sources_tracking(self, search_tool):
        """Test that sources are tracked correctly"""
        # Reset sources
        search_tool.last_sources = []

        # Perform search
        result = search_tool.execute(query="machine learning")

        # Check that sources were tracked
        assert len(search_tool.last_sources) > 0

        # Check source structure
        source = search_tool.last_sources[0]
        assert isinstance(source, dict)
        assert 'title' in source
        assert 'link' in source
        assert "Introduction to Machine Learning" in source['title']

    def test_sources_include_lesson_links(self, search_tool):
        """Test that sources include lesson links when available"""
        search_tool.last_sources = []

        result = search_tool.execute(
            query="supervised learning",
            lesson_number=2
        )

        assert len(search_tool.last_sources) > 0
        source = search_tool.last_sources[0]
        assert source['link'] is not None
        assert "lesson2" in source['link']

    def test_result_formatting(self, search_tool):
        """Test that results are formatted correctly"""
        result = search_tool.execute(query="machine learning")

        # Should have context headers in brackets
        assert "[Introduction to Machine Learning" in result
        assert "Lesson" in result
        # Multiple results should be separated by double newlines
        if result.count("[Introduction") > 1:
            assert "\n\n" in result

    def test_get_tool_definition(self, search_tool):
        """Test that tool definition is valid"""
        tool_def = search_tool.get_tool_definition()

        assert isinstance(tool_def, dict)
        assert tool_def["name"] == "search_course_content"
        assert "description" in tool_def
        assert "input_schema" in tool_def

        # Check input schema structure
        schema = tool_def["input_schema"]
        assert schema["type"] == "object"
        assert "properties" in schema
        assert "query" in schema["properties"]
        assert "course_name" in schema["properties"]
        assert "lesson_number" in schema["properties"]
        assert schema["required"] == ["query"]


class TestToolManager:
    """Tests for ToolManager"""

    def test_register_tool(self, search_tool):
        """Test tool registration"""
        manager = ToolManager()
        manager.register_tool(search_tool)

        assert "search_course_content" in manager.tools

    def test_get_tool_definitions(self, tool_manager):
        """Test getting all tool definitions"""
        definitions = tool_manager.get_tool_definitions()

        assert isinstance(definitions, list)
        assert len(definitions) > 0
        assert definitions[0]["name"] == "search_course_content"

    def test_execute_tool(self, tool_manager):
        """Test executing a tool by name"""
        result = tool_manager.execute_tool(
            "search_course_content",
            query="machine learning"
        )

        assert isinstance(result, str)
        assert len(result) > 0

    def test_execute_nonexistent_tool(self, tool_manager):
        """Test executing a non-existent tool"""
        result = tool_manager.execute_tool(
            "nonexistent_tool",
            query="test"
        )

        assert "not found" in result.lower()

    def test_get_last_sources(self, tool_manager):
        """Test getting sources from last search"""
        # Execute a search
        tool_manager.execute_tool(
            "search_course_content",
            query="neural networks"
        )

        sources = tool_manager.get_last_sources()
        assert isinstance(sources, list)
        assert len(sources) > 0

    def test_reset_sources(self, tool_manager):
        """Test resetting sources"""
        # Execute a search
        tool_manager.execute_tool(
            "search_course_content",
            query="machine learning"
        )

        # Verify sources exist
        assert len(tool_manager.get_last_sources()) > 0

        # Reset
        tool_manager.reset_sources()

        # Verify sources are cleared
        assert len(tool_manager.get_last_sources()) == 0
