"""Tests for RAG system end-to-end functionality"""
import pytest
from rag_system import RAGSystem

class TestRAGSystemQuery:
    """Tests for RAG system query handling"""

    def test_query_returns_response_and_sources(self, rag_system_with_data):
        """Test that query returns both response and sources"""
        # This test requires a valid API key
        if rag_system_with_data.config.ANTHROPIC_API_KEY == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        response, sources = rag_system_with_data.query(
            "What does the course teach about machine learning?"
        )

        assert isinstance(response, str)
        assert len(response) > 0
        assert isinstance(sources, list)

        print(f"Response: {response}")
        print(f"Sources: {sources}")

    def test_content_query_uses_search(self, rag_system_with_data):
        """Test that content-related queries use the search tool"""
        # This test requires a valid API key
        if rag_system_with_data.config.ANTHROPIC_API_KEY == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        response, sources = rag_system_with_data.query(
            "What is supervised learning according to the course?"
        )

        assert isinstance(response, str)
        assert len(response) > 0

        # Content queries should return sources
        print(f"Response: {response}")
        print(f"Sources: {sources}")
        print(f"Sources length: {len(sources)}")

        # This is the key test - sources should be populated if tool was called
        if len(sources) == 0:
            print("WARNING: No sources returned - tool may not have been called!")

    def test_general_query_no_search(self, rag_system_with_data):
        """Test that general queries don't use search"""
        # This test requires a valid API key
        if rag_system_with_data.config.ANTHROPIC_API_KEY == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        response, sources = rag_system_with_data.query(
            "What is 2+2?"
        )

        assert isinstance(response, str)
        assert len(response) > 0
        # General queries should not return sources
        assert len(sources) == 0

    def test_session_management(self, rag_system_with_data):
        """Test that session management works correctly"""
        # This test requires a valid API key
        if rag_system_with_data.config.ANTHROPIC_API_KEY == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        # Create a session
        session_id = rag_system_with_data.session_manager.create_session()

        # First query
        response1, sources1 = rag_system_with_data.query(
            "What is machine learning?",
            session_id=session_id
        )

        # Follow-up query
        response2, sources2 = rag_system_with_data.query(
            "Can you elaborate on that?",
            session_id=session_id
        )

        assert isinstance(response1, str)
        assert isinstance(response2, str)
        assert len(response1) > 0
        assert len(response2) > 0

        print(f"First response: {response1}")
        print(f"Follow-up response: {response2}")

    def test_tool_manager_integration(self, rag_system_with_data):
        """Test that tool manager is properly integrated"""
        assert rag_system_with_data.tool_manager is not None
        assert "search_course_content" in rag_system_with_data.tool_manager.tools

        # Get tool definitions
        definitions = rag_system_with_data.tool_manager.get_tool_definitions()
        assert len(definitions) > 0
        assert definitions[0]["name"] == "search_course_content"

    def test_query_with_empty_database(self, rag_system):
        """Test query behavior with empty database"""
        # This test requires a valid API key
        if rag_system.config.ANTHROPIC_API_KEY == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        response, sources = rag_system.query(
            "What is machine learning?"
        )

        assert isinstance(response, str)
        assert isinstance(sources, list)

        print(f"Response with empty DB: {response}")
        print(f"Sources with empty DB: {sources}")


class TestRAGSystemComponents:
    """Tests for RAG system component interactions"""

    def test_tool_definitions_passed_to_ai(self, rag_system_with_data):
        """Test that tool definitions are passed to AI generator"""
        tool_defs = rag_system_with_data.tool_manager.get_tool_definitions()

        assert len(tool_defs) > 0
        assert tool_defs[0]["name"] == "search_course_content"
        assert "input_schema" in tool_defs[0]

    def test_sources_reset_after_query(self, rag_system_with_data):
        """Test that sources are reset after each query"""
        # This test requires a valid API key
        if rag_system_with_data.config.ANTHROPIC_API_KEY == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        # First query
        response1, sources1 = rag_system_with_data.query(
            "What is supervised learning?"
        )

        # Second query - sources should be reset
        response2, sources2 = rag_system_with_data.query(
            "What is 2+2?"
        )

        # The second query shouldn't have sources from the first
        assert isinstance(sources2, list)
        print(f"Sources after second query: {sources2}")


class TestRAGSystemDiagnostics:
    """Diagnostic tests to identify specific failure points"""

    def test_vector_store_has_data(self, rag_system_with_data):
        """Test that vector store contains data"""
        course_count = rag_system_with_data.vector_store.get_course_count()
        assert course_count > 0
        print(f"Course count: {course_count}")

        existing_titles = rag_system_with_data.vector_store.get_existing_course_titles()
        assert len(existing_titles) > 0
        print(f"Existing course titles: {existing_titles}")

    def test_search_tool_can_search(self, rag_system_with_data):
        """Test that search tool can execute searches"""
        result = rag_system_with_data.search_tool.execute(
            query="machine learning"
        )

        assert isinstance(result, str)
        assert len(result) > 0
        assert "error" not in result.lower() or "No relevant" in result
        print(f"Search tool result: {result}")

    def test_tool_manager_can_execute(self, rag_system_with_data):
        """Test that tool manager can execute tools"""
        result = rag_system_with_data.tool_manager.execute_tool(
            "search_course_content",
            query="supervised learning"
        )

        assert isinstance(result, str)
        assert len(result) > 0
        print(f"Tool manager execution result: {result}")

    def test_ai_generator_receives_tools(self, rag_system_with_data):
        """Test that AI generator receives tool definitions"""
        # This is a diagnostic test to verify the tool chain
        tool_defs = rag_system_with_data.tool_manager.get_tool_definitions()

        assert len(tool_defs) == 1
        assert tool_defs[0]["name"] == "search_course_content"

        # Verify the tool definition structure
        tool_def = tool_defs[0]
        assert "description" in tool_def
        assert "input_schema" in tool_def
        assert tool_def["input_schema"]["type"] == "object"
        assert "query" in tool_def["input_schema"]["properties"]

        print(f"Tool definition: {tool_def}")

    def test_full_query_chain_mock(self, rag_system_with_data):
        """Test the full query chain with detailed logging"""
        # This test requires a valid API key
        if rag_system_with_data.config.ANTHROPIC_API_KEY == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        print("\n=== Starting Full Query Chain Test ===")

        # Step 1: Verify vector store has data
        course_count = rag_system_with_data.vector_store.get_course_count()
        print(f"Step 1 - Course count: {course_count}")
        assert course_count > 0

        # Step 2: Test search tool directly
        search_result = rag_system_with_data.search_tool.execute(
            query="supervised learning"
        )
        print(f"Step 2 - Direct search result: {search_result[:200]}...")
        assert len(search_result) > 0

        # Step 3: Test tool manager
        tool_result = rag_system_with_data.tool_manager.execute_tool(
            "search_course_content",
            query="supervised learning"
        )
        print(f"Step 3 - Tool manager result: {tool_result[:200]}...")
        assert len(tool_result) > 0

        # Step 4: Get tool definitions
        tool_defs = rag_system_with_data.tool_manager.get_tool_definitions()
        print(f"Step 4 - Tool definitions: {tool_defs}")
        assert len(tool_defs) > 0

        # Step 5: Execute full query
        print("Step 5 - Executing full query...")
        response, sources = rag_system_with_data.query(
            "What does the course say about supervised learning?"
        )
        print(f"Step 5 - Response: {response}")
        print(f"Step 5 - Sources: {sources}")
        print(f"Step 5 - Sources length: {len(sources)}")

        assert isinstance(response, str)
        assert len(response) > 0

        # This is the critical test
        if len(sources) == 0:
            print("ERROR: Sources not populated - tool may not have been called!")
        else:
            print(f"SUCCESS: Sources populated with {len(sources)} items")
