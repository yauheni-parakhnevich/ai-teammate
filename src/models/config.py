import os
from dataclasses import dataclass


@dataclass(frozen=True)
class JiraConfig:
    base_url: str
    email: str
    api_token: str
    webhook_secret: str


@dataclass(frozen=True)
class AzureOpenAIConfig:
    endpoint: str
    api_key: str
    deployment_name: str


@dataclass(frozen=True)
class BlobStorageConfig:
    connection_string: str
    container_name: str
    project_context_blob_name: str
    story_template_blob_name: str


@dataclass(frozen=True)
class AppConfig:
    jira: JiraConfig
    openai: AzureOpenAIConfig
    blob_storage: BlobStorageConfig


def load_config() -> AppConfig:
    """Load configuration from environment variables."""
    return AppConfig(
        jira=JiraConfig(
            base_url=os.environ["JIRA_BASE_URL"],
            email=os.environ["JIRA_EMAIL"],
            api_token=os.environ["JIRA_API_TOKEN"],
            webhook_secret=os.environ["JIRA_WEBHOOK_SECRET"],
        ),
        openai=AzureOpenAIConfig(
            endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
            deployment_name=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"],
        ),
        blob_storage=BlobStorageConfig(
            connection_string=os.environ["AZURE_STORAGE_CONNECTION_STRING"],
            container_name=os.environ["BLOB_CONTAINER_NAME"],
            project_context_blob_name=os.environ.get(
                "PROJECT_CONTEXT_BLOB_NAME", "project_context.md"
            ),
            story_template_blob_name=os.environ.get(
                "STORY_TEMPLATE_BLOB_NAME", "story_template.md"
            ),
        ),
    )
