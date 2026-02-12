import logging

from src.clients.openai_client import AzureOpenAIClient
from src.models.jira_models import JiraWebhookPayload

logger = logging.getLogger(__name__)


class StoryGeneratorService:
    """Orchestrates story description generation using MCP Atlassian tools."""

    def __init__(self, openai_client: AzureOpenAIClient):
        self._openai_client = openai_client

    async def generate_and_update_story(
        self, payload: JiraWebhookPayload
    ) -> dict[str, str]:
        """
        Generate a story description and update the Jira issue using MCP.

        The agent autonomously:
        - Fetches project context from Confluence
        - Fetches story template from Confluence
        - Fetches Jira issue details
        - Generates and updates the description
        - Adds label and reassigns

        Args:
            payload: Jira webhook payload

        Returns:
            Dictionary with status and message
        """
        issue_key = payload.issue_key
        reporter_username = payload.reporter_username

        logger.info(f"Generating description for story {issue_key}")

        try:
            agent_result = await self._openai_client.generate_and_update_story(
                issue_key=issue_key,
                reporter_username=reporter_username,
            )
            logger.info(f"MCP agent completed for {issue_key}: {agent_result}")
        except Exception as e:
            logger.error(f"MCP agent failed for {issue_key}: {e}")
            raise

        return {
            "status": "success",
            "message": f"Successfully generated description for {issue_key}",
            "issue_key": issue_key,
            "agent_result": agent_result,
        }
