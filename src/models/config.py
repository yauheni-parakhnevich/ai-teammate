import os
from dataclasses import dataclass


@dataclass(frozen=True)
class JiraWebhookConfig:
    webhook_secret: str
    ai_teammate_username: str


@dataclass(frozen=True)
class AzureOpenAIConfig:
    endpoint: str
    api_key: str
    deployment_name: str
    api_version: str = "2024-08-01-preview"


@dataclass(frozen=True)
class ConfluenceConfig:
    project_context_page_id: str
    story_template_page_id: str


@dataclass(frozen=True)
class McpConfig:
    sse_url: str = "http://localhost:9000/sse"


@dataclass(frozen=True)
class AppConfig:
    jira_webhook: JiraWebhookConfig
    openai: AzureOpenAIConfig
    confluence: ConfluenceConfig
    mcp: McpConfig


def load_config() -> AppConfig:
    """Load configuration from environment variables."""
    return AppConfig(
        jira_webhook=JiraWebhookConfig(
            webhook_secret=os.environ["JIRA_WEBHOOK_SECRET"],
            ai_teammate_username=os.environ.get("AI_TEAMMATE_USERNAME", "ai_teammate"),
        ),
        openai=AzureOpenAIConfig(
            endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
            deployment_name=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"],
            api_version=os.environ.get(
                "AZURE_OPENAI_API_VERSION", "2024-08-01-preview"
            ),
        ),
        confluence=ConfluenceConfig(
            project_context_page_id=os.environ["CONFLUENCE_PROJECT_CONTEXT_PAGE_ID"],
            story_template_page_id=os.environ["CONFLUENCE_STORY_TEMPLATE_PAGE_ID"],
        ),
        mcp=McpConfig(
            sse_url=os.environ.get("MCP_ATLASSIAN_SSE_URL", "http://localhost:9000/sse"),
        ),
    )
