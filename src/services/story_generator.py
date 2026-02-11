import logging

from src.clients.jira_client import JiraClient
from src.clients.openai_client import AzureOpenAIClient
from src.clients.blob_storage_client import BlobStorageClient
from src.models.jira_models import JiraWebhookPayload
from src.services.webhook_processor import WebhookProcessor

logger = logging.getLogger(__name__)


class StoryGeneratorService:
    """Orchestrates story description generation."""

    COMPLETION_COMMENT = (
        "AI Teammate has generated a story description based on the project context "
        "and story template. Please review and adjust as needed."
    )

    def __init__(
        self,
        jira_client: JiraClient,
        openai_client: AzureOpenAIClient,
        blob_storage_client: BlobStorageClient,
    ):
        self._jira_client = jira_client
        self._openai_client = openai_client
        self._blob_storage_client = blob_storage_client

    async def generate_and_update_story(
        self, payload: JiraWebhookPayload
    ) -> dict[str, str]:
        """
        Generate a story description and update the Jira issue.

        Args:
            payload: Jira webhook payload

        Returns:
            Dictionary with status and message
        """
        issue_key = payload.issue_key
        reporter_username = payload.reporter_username

        logger.info(f"Generating description for story {issue_key}")

        # Fetch latest issue data from Jira
        try:
            issue_data = await self._jira_client.get_issue(issue_key)
            story_title = issue_data.get("fields", {}).get("summary", "")
            current_description = issue_data.get("fields", {}).get("description") or ""
            logger.info(f"Fetched issue {issue_key}: '{story_title}'")
        except Exception as e:
            logger.error(f"Failed to fetch issue from Jira: {e}")
            raise

        # Read templates from blob storage
        try:
            project_context = await self._blob_storage_client.read_project_context()
            story_template = await self._blob_storage_client.read_story_template()
        except Exception as e:
            logger.error(f"Failed to read templates from blob storage: {e}")
            raise

        # Generate description using OpenAI
        try:
            generated_description = (
                await self._openai_client.generate_story_description(
                    story_title=story_title,
                    current_description=current_description,
                    project_context=project_context,
                    story_template=story_template,
                )
            )
        except Exception as e:
            logger.error(f"Failed to generate description with OpenAI: {e}")
            raise

        # Update Jira issue
        try:
            # 1. Update description (markdown is supported by Jira Server/DC)
            await self._jira_client.update_issue_description(
                issue_key, generated_description
            )
            logger.info(f"Updated description for {issue_key}")

            # 2. Add ai_teammate label
            await self._jira_client.add_label(
                issue_key, WebhookProcessor.AI_TEAMMATE_LABEL
            )
            logger.info(f"Added label to {issue_key}")

            # 3. Add completion comment
            await self._jira_client.add_comment(issue_key, self.COMPLETION_COMMENT)
            logger.info(f"Added comment to {issue_key}")

            # 4. Reassign to reporter
            if reporter_username:
                await self._jira_client.assign_issue(issue_key, reporter_username)
                logger.info(f"Reassigned {issue_key} to reporter ({reporter_username})")
            else:
                logger.warning(f"No reporter found for {issue_key}, skipping reassign")

        except Exception as e:
            logger.error(f"Failed to update Jira issue {issue_key}: {e}")
            raise

        return {
            "status": "success",
            "message": f"Successfully generated description for {issue_key}",
            "issue_key": issue_key,
        }
