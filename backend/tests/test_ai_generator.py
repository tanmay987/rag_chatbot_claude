"""Tests for AIGenerator and tool calling"""
import pytest
from unittest.mock import Mock, MagicMock, patch
from ai_generator import AIGenerator

class TestAIGeneratorToolCalling:
    """Tests for AIGenerator tool calling functionality"""

    def test_generate_response_without_tools(self, ai_generator):
        """Test basic response generation without tools"""
        # This test requires a valid API key
        if ai_generator.client.api_key == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        response = ai_generator.generate_response(
            query="What is 2+2?"
        )

        assert isinstance(response, str)
        assert len(response) > 0

    def test_generate_response_with_tools_definition(self, ai_generator, tool_manager):
        """Test that tools are properly passed to the API"""
        # This test requires a valid API key
        if ai_generator.client.api_key == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        tool_definitions = tool_manager.get_tool_definitions()

        response = ai_generator.generate_response(
            query="What is machine learning?",
            tools=tool_definitions,
            tool_manager=tool_manager
        )

        assert isinstance(response, str)
        assert len(response) > 0

    def test_tool_execution_flow(self, ai_generator, tool_manager):
        """Test that tool execution flow works correctly"""
        # This test requires a valid API key
        if ai_generator.client.api_key == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        tool_definitions = tool_manager.get_tool_definitions()

        # Ask a question that should trigger tool use
        response = ai_generator.generate_response(
            query="What does the course say about supervised learning?",
            tools=tool_definitions,
            tool_manager=tool_manager
        )

        assert isinstance(response, str)
        assert len(response) > 0
        # The response should contain information about supervised learning
        # (assuming the tool was called and returned results)

    @patch('anthropic.Anthropic')
    def test_handle_tool_execution_mock(self, mock_anthropic_class, ai_generator, tool_manager):
        """Test tool execution handling with mocked API responses"""
        # Create a mock response with tool use
        mock_content_block = Mock()
        mock_content_block.type = "tool_use"
        mock_content_block.name = "search_course_content"
        mock_content_block.input = {"query": "machine learning"}
        mock_content_block.id = "test_tool_id_123"

        initial_response = Mock()
        initial_response.stop_reason = "tool_use"
        initial_response.content = [mock_content_block]

        # Create a mock final response
        mock_text_block = Mock()
        mock_text_block.text = "Machine learning is a field of AI."

        final_response = Mock()
        final_response.content = [mock_text_block]

        # Set up the mock client
        mock_client = Mock()
        mock_client.messages.create.return_value = final_response
        ai_generator.client = mock_client

        # Test the internal method
        base_params = {
            "messages": [{"role": "user", "content": "What is ML?"}],
            "system": "You are a helpful assistant."
        }

        result = ai_generator._handle_tool_execution(
            initial_response,
            base_params,
            tool_manager
        )

        assert result == "Machine learning is a field of AI."
        # Verify that the API was called with tool results
        mock_client.messages.create.assert_called_once()

    def test_system_prompt_includes_instructions(self, ai_generator):
        """Test that the system prompt includes proper instructions"""
        system_prompt = AIGenerator.SYSTEM_PROMPT

        # Check for key instructions
        assert "search tool" in system_prompt.lower()
        assert "one search per query" in system_prompt.lower()
        assert "brief" in system_prompt.lower() or "concise" in system_prompt.lower()

    def test_conversation_history_handling(self, ai_generator):
        """Test that conversation history is properly included"""
        # This test requires a valid API key
        if ai_generator.client.api_key == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        history = "User: What is ML?\nAssistant: Machine learning is a branch of AI."

        response = ai_generator.generate_response(
            query="Can you elaborate?",
            conversation_history=history
        )

        assert isinstance(response, str)
        assert len(response) > 0

    @patch('anthropic.Anthropic')
    def test_api_parameters_correct(self, mock_anthropic_class, test_config):
        """Test that API parameters are set correctly"""
        mock_client = Mock()
        mock_response = Mock()
        mock_text = Mock()
        mock_text.text = "Test response"
        mock_response.content = [mock_text]
        mock_response.stop_reason = "end_turn"
        mock_client.messages.create.return_value = mock_response

        # Create AI generator with mocked client
        generator = AIGenerator(
            api_key="test-key",
            model=test_config.ANTHROPIC_MODEL
        )
        generator.client = mock_client

        generator.generate_response(query="Test query")

        # Verify the API was called with correct parameters
        call_args = mock_client.messages.create.call_args
        assert call_args is not None

        kwargs = call_args.kwargs
        assert kwargs["model"] == test_config.ANTHROPIC_MODEL
        assert kwargs["temperature"] == 0
        assert kwargs["max_tokens"] == 800
        assert len(kwargs["messages"]) == 1
        assert kwargs["messages"][0]["role"] == "user"


class TestAIGeneratorIntegration:
    """Integration tests for AIGenerator with actual API calls"""

    def test_content_query_triggers_tool(self, ai_generator, tool_manager):
        """Test that content-related queries trigger the search tool"""
        # This test requires a valid API key
        if ai_generator.client.api_key == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        tool_definitions = tool_manager.get_tool_definitions()

        # Reset sources
        tool_manager.reset_sources()

        # Ask a content-specific question
        response = ai_generator.generate_response(
            query="What does the course teach about neural networks?",
            tools=tool_definitions,
            tool_manager=tool_manager
        )

        # Check if sources were populated (indicates tool was called)
        sources = tool_manager.get_last_sources()

        assert isinstance(response, str)
        assert len(response) > 0

        # If the tool was properly called, we should have sources
        # Note: This might not always be true if Claude decides not to use the tool
        print(f"Response: {response}")
        print(f"Sources: {sources}")

    def test_general_query_no_tool(self, ai_generator, tool_manager):
        """Test that general knowledge queries don't trigger the tool"""
        # This test requires a valid API key
        if ai_generator.client.api_key == "test-key-placeholder":
            pytest.skip("Skipping: requires valid API key")

        tool_definitions = tool_manager.get_tool_definitions()

        # Reset sources
        tool_manager.reset_sources()

        # Ask a general question
        response = ai_generator.generate_response(
            query="What is 2+2?",
            tools=tool_definitions,
            tool_manager=tool_manager
        )

        sources = tool_manager.get_last_sources()

        assert isinstance(response, str)
        assert len(response) > 0
        # General questions shouldn't use the search tool
        assert len(sources) == 0
