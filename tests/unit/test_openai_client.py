import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.clients.openai_client import AzureOpenAIClient
from src.models.config import AzureOpenAIConfig, McpConfig, ConfluenceConfig


@pytest.fixture
def openai_config() -> AzureOpenAIConfig:
    """Sample Azure OpenAI configuration."""
    return AzureOpenAIConfig(
        endpoint="https://test.openai.azure.com",
        api_key="test-api-key",
        deployment_name="gpt-4",
        api_version="2024-08-01-preview",
    )


@pytest.fixture
def mcp_config() -> McpConfig:
    """Sample MCP configuration."""
    return McpConfig(
        sse_url="http://localhost:9000/sse",
    )


@pytest.fixture
def confluence_config() -> ConfluenceConfig:
    """Sample Confluence configuration."""
    return ConfluenceConfig(
        project_context_page_id="123456789",
        story_template_page_id="987654321",
    )


class TestAzureOpenAIClient:
    """Tests for AzureOpenAIClient initialization."""

    @patch("src.clients.openai_client.AsyncAzureOpenAI")
    @patch("src.clients.openai_client.OpenAIChatCompletionsModel")
    def test_client_initialization(
        self,
        mock_model_class,
        mock_azure_client_class,
        openai_config,
        mcp_config,
        confluence_config,
    ):
        """Test that client initializes with correct configuration."""
        client = AzureOpenAIClient(openai_config, mcp_config, confluence_config)

        mock_azure_client_class.assert_called_once_with(
            azure_endpoint="https://test.openai.azure.com",
            api_key="test-api-key",
            api_version="2024-08-01-preview",
        )
        mock_model_class.assert_called_once()
        assert client._config == openai_config
        assert client._mcp_config == mcp_config
        assert client._confluence_config == confluence_config


class TestGenerateAndUpdateStory:
    """Tests for generate_and_update_story MCP integration."""

    @pytest.mark.asyncio
    @patch("src.clients.openai_client.MCPServerSse")
    @patch("src.clients.openai_client.Runner")
    @patch("src.clients.openai_client.Agent")
    @patch("src.clients.openai_client.OpenAIChatCompletionsModel")
    @patch("src.clients.openai_client.AsyncAzureOpenAI")
    async def test_generate_and_update_story(
        self,
        mock_azure_client_class,
        mock_model_class,
        mock_agent_class,
        mock_runner_class,
        mock_mcp_server_class,
        openai_config,
        mcp_config,
        confluence_config,
    ):
        """Test generate_and_update_story uses MCPServerSse."""
        mock_result = MagicMock()
        mock_result.final_output = "Updated PROJ-123 with generated description"
        mock_runner_class.run = AsyncMock(return_value=mock_result)

        mock_server_instance = MagicMock()
        mock_mcp_server_class.return_value.__aenter__ = AsyncMock(
            return_value=mock_server_instance
        )
        mock_mcp_server_class.return_value.__aexit__ = AsyncMock(return_value=None)

        client = AzureOpenAIClient(openai_config, mcp_config, confluence_config)

        result = await client.generate_and_update_story(
            issue_key="PROJ-123",
            reporter_username="john.doe",
        )

        assert result == "Updated PROJ-123 with generated description"
        mock_mcp_server_class.assert_called_once_with(
            name="atlassian",
            params={"url": "http://localhost:9000/sse"},
        )
        mock_agent_class.assert_called_once()
        mock_runner_class.run.assert_called_once()

        agent_call_kwargs = mock_agent_class.call_args.kwargs
        assert agent_call_kwargs["name"] == "StoryWriter"
        assert agent_call_kwargs["mcp_servers"] == [mock_server_instance]
        assert "confluence_get_page" in agent_call_kwargs["instructions"]
        assert "jira_get_issue" in agent_call_kwargs["instructions"]
        assert "jira_update_issue" in agent_call_kwargs["instructions"]
        assert "123456789" in agent_call_kwargs["instructions"]
        assert "987654321" in agent_call_kwargs["instructions"]
        assert "john.doe" in agent_call_kwargs["instructions"]

    @pytest.mark.asyncio
    @patch("src.clients.openai_client.MCPServerSse")
    @patch("src.clients.openai_client.Runner")
    @patch("src.clients.openai_client.Agent")
    @patch("src.clients.openai_client.OpenAIChatCompletionsModel")
    @patch("src.clients.openai_client.AsyncAzureOpenAI")
    async def test_generate_and_update_story_without_reporter(
        self,
        mock_azure_client_class,
        mock_model_class,
        mock_agent_class,
        mock_runner_class,
        mock_mcp_server_class,
        openai_config,
        mcp_config,
        confluence_config,
    ):
        """Test generate_and_update_story without reporter username."""
        mock_result = MagicMock()
        mock_result.final_output = "Updated issue"
        mock_runner_class.run = AsyncMock(return_value=mock_result)

        mock_server_instance = MagicMock()
        mock_mcp_server_class.return_value.__aenter__ = AsyncMock(
            return_value=mock_server_instance
        )
        mock_mcp_server_class.return_value.__aexit__ = AsyncMock(return_value=None)

        client = AzureOpenAIClient(openai_config, mcp_config, confluence_config)

        result = await client.generate_and_update_story(
            issue_key="PROJ-456",
            reporter_username=None,
        )

        assert result == "Updated issue"
        agent_call_kwargs = mock_agent_class.call_args.kwargs
        # Should not contain reassign instruction when no reporter
        assert "Reassign the issue" not in agent_call_kwargs["instructions"]

    @pytest.mark.asyncio
    @patch("src.clients.openai_client.MCPServerSse")
    @patch("src.clients.openai_client.Runner")
    @patch("src.clients.openai_client.Agent")
    @patch("src.clients.openai_client.OpenAIChatCompletionsModel")
    @patch("src.clients.openai_client.AsyncAzureOpenAI")
    async def test_generate_and_update_story_none_output(
        self,
        mock_azure_client_class,
        mock_model_class,
        mock_agent_class,
        mock_runner_class,
        mock_mcp_server_class,
        openai_config,
        mcp_config,
        confluence_config,
    ):
        """Test handling of None output from MCP agent."""
        mock_result = MagicMock()
        mock_result.final_output = None
        mock_runner_class.run = AsyncMock(return_value=mock_result)

        mock_server_instance = MagicMock()
        mock_mcp_server_class.return_value.__aenter__ = AsyncMock(
            return_value=mock_server_instance
        )
        mock_mcp_server_class.return_value.__aexit__ = AsyncMock(return_value=None)

        client = AzureOpenAIClient(openai_config, mcp_config, confluence_config)

        result = await client.generate_and_update_story(
            issue_key="PROJ-789",
        )

        assert result == ""

    @pytest.mark.asyncio
    @patch("src.clients.openai_client.MCPServerSse")
    @patch("src.clients.openai_client.Runner")
    @patch("src.clients.openai_client.Agent")
    @patch("src.clients.openai_client.OpenAIChatCompletionsModel")
    @patch("src.clients.openai_client.AsyncAzureOpenAI")
    async def test_model_settings_configured(
        self,
        mock_azure_client_class,
        mock_model_class,
        mock_agent_class,
        mock_runner_class,
        mock_mcp_server_class,
        openai_config,
        mcp_config,
        confluence_config,
    ):
        """Test that model settings are properly configured."""
        mock_result = MagicMock()
        mock_result.final_output = "Result"
        mock_runner_class.run = AsyncMock(return_value=mock_result)

        mock_server_instance = MagicMock()
        mock_mcp_server_class.return_value.__aenter__ = AsyncMock(
            return_value=mock_server_instance
        )
        mock_mcp_server_class.return_value.__aexit__ = AsyncMock(return_value=None)

        client = AzureOpenAIClient(openai_config, mcp_config, confluence_config)

        await client.generate_and_update_story(
            issue_key="PROJ-123",
        )

        agent_call_kwargs = mock_agent_class.call_args.kwargs
        model_settings = agent_call_kwargs["model_settings"]
        assert model_settings.temperature == 0.7
        assert model_settings.max_tokens == 4000


class TestBuildMcpInstructions:
    """Tests for _build_mcp_instructions helper method."""

    def test_build_mcp_instructions_includes_confluence_steps(
        self, openai_config, mcp_config, confluence_config
    ):
        """Test that MCP instructions include Confluence page fetching."""
        with patch("src.clients.openai_client.AsyncAzureOpenAI"):
            with patch("src.clients.openai_client.OpenAIChatCompletionsModel"):
                client = AzureOpenAIClient(openai_config, mcp_config, confluence_config)

        instructions = client._build_mcp_instructions(reporter_username=None)

        assert "confluence_get_page" in instructions
        assert "123456789" in instructions
        assert "987654321" in instructions
        assert "Project Context" in instructions
        assert "Story Template" in instructions

    def test_build_mcp_instructions_includes_jira_markup(
        self, openai_config, mcp_config, confluence_config
    ):
        """Test that MCP instructions include Jira Wiki Markup guidance."""
        with patch("src.clients.openai_client.AsyncAzureOpenAI"):
            with patch("src.clients.openai_client.OpenAIChatCompletionsModel"):
                client = AzureOpenAIClient(openai_config, mcp_config, confluence_config)

        instructions = client._build_mcp_instructions(reporter_username=None)

        assert "Jira Wiki Markup" in instructions
        assert "h1. h2. h3." in instructions
        assert "*text*" in instructions
        assert "NOT Markdown" in instructions

    def test_build_mcp_instructions_with_reporter(
        self, openai_config, mcp_config, confluence_config
    ):
        """Test that MCP instructions include reassign step when reporter provided."""
        with patch("src.clients.openai_client.AsyncAzureOpenAI"):
            with patch("src.clients.openai_client.OpenAIChatCompletionsModel"):
                client = AzureOpenAIClient(openai_config, mcp_config, confluence_config)

        instructions = client._build_mcp_instructions(reporter_username="jane.doe")

        assert "Reassign the issue to the reporter" in instructions
        assert "jane.doe" in instructions

    def test_build_mcp_instructions_includes_jira_steps(
        self, openai_config, mcp_config, confluence_config
    ):
        """Test that MCP instructions include Jira operations."""
        with patch("src.clients.openai_client.AsyncAzureOpenAI"):
            with patch("src.clients.openai_client.OpenAIChatCompletionsModel"):
                client = AzureOpenAIClient(openai_config, mcp_config, confluence_config)

        instructions = client._build_mcp_instructions(reporter_username=None)

        assert "jira_get_issue" in instructions
        assert "jira_update_issue" in instructions
        assert "ai_teammate" in instructions

    def test_build_mcp_instructions_includes_comment_step(
        self, openai_config, mcp_config, confluence_config
    ):
        """Test that MCP instructions include adding a summary comment."""
        with patch("src.clients.openai_client.AsyncAzureOpenAI"):
            with patch("src.clients.openai_client.OpenAIChatCompletionsModel"):
                client = AzureOpenAIClient(openai_config, mcp_config, confluence_config)

        instructions = client._build_mcp_instructions(reporter_username=None)

        assert "jira_add_comment" in instructions
        assert "AI Teammate Summary" in instructions
        assert "review" in instructions.lower()
