import json
import logging
import os

import azure.functions as func

from src.models.config import load_config
from src.models.jira_models import JiraWebhookPayload
from src.clients.jira_client import JiraClient
from src.clients.openai_client import AzureOpenAIClient
from src.clients.blob_storage_client import BlobStorageClient
from src.security.webhook_validator import WebhookValidator
from src.services.webhook_processor import WebhookProcessor, ProcessingDecision
from src.services.story_generator import StoryGeneratorService

app = func.FunctionApp()

logger = logging.getLogger(__name__)


@app.route(route="jira-webhook", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
async def jira_webhook(req: func.HttpRequest) -> func.HttpResponse:
    """
    HTTP trigger for Jira webhooks.

    Processes story assignments and generates descriptions using Azure OpenAI.
    """
    logger.info("Received Jira webhook request")

    try:
        config = load_config()
    except KeyError as e:
        logger.error(f"Missing configuration: {e}")
        return func.HttpResponse(
            json.dumps({"error": "Server configuration error"}),
            status_code=500,
            mimetype="application/json",
        )

    # Validate webhook API key header
    webhook_secret = req.headers.get("X-Webhook-Secret")
    validator = WebhookValidator(config.jira.webhook_secret)

    if not validator.validate(webhook_secret):
        logger.warning("Invalid or missing webhook secret")
        return func.HttpResponse(
            json.dumps({"error": "Unauthorized"}),
            status_code=401,
            mimetype="application/json",
        )

    # Parse webhook payload
    try:
        payload_data = req.get_json()
        payload = JiraWebhookPayload.model_validate(payload_data)
    except Exception as e:
        logger.error(f"Failed to parse webhook payload: {e}")
        return func.HttpResponse(
            json.dumps({"error": "Invalid payload"}),
            status_code=400,
            mimetype="application/json",
        )

    # Check if we should process this webhook
    ai_teammate_account_id = os.environ.get("AI_TEAMMATE_ACCOUNT_ID", config.jira.email)
    processor = WebhookProcessor(ai_teammate_account_id)
    result = processor.should_process(payload)

    if result.decision == ProcessingDecision.SKIP:
        logger.info(f"Skipping webhook: {result.reason}")
        return func.HttpResponse(
            json.dumps({"status": "skipped", "reason": result.reason}),
            status_code=200,
            mimetype="application/json",
        )

    # Process the story
    jira_client = JiraClient(config.jira)
    openai_client = AzureOpenAIClient(config.openai)
    blob_client = BlobStorageClient(config.blob_storage)

    try:
        generator = StoryGeneratorService(jira_client, openai_client, blob_client)
        result = await generator.generate_and_update_story(payload)

        return func.HttpResponse(
            json.dumps(result),
            status_code=200,
            mimetype="application/json",
        )
    except Exception as e:
        logger.error(f"Failed to process story: {e}", exc_info=True)
        return func.HttpResponse(
            json.dumps({"error": "Failed to process story", "details": str(e)}),
            status_code=500,
            mimetype="application/json",
        )
    finally:
        await blob_client.close()
