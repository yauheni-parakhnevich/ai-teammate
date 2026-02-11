import logging
from dataclasses import dataclass
from enum import Enum

from src.models.jira_models import JiraWebhookPayload

logger = logging.getLogger(__name__)


class ProcessingDecision(Enum):
    """Decisions for webhook processing."""

    PROCESS = "process"
    SKIP = "skip"


@dataclass
class WebhookProcessingResult:
    """Result of webhook processing decision."""

    decision: ProcessingDecision
    reason: str


class WebhookProcessor:
    """Processes Jira webhooks and determines if action is needed."""

    SUPPORTED_ISSUE_TYPES = {"Story"}
    AI_TEAMMATE_LABEL = "ai_teammate"

    def __init__(self, ai_teammate_username: str):
        """
        Initialize the webhook processor.

        Args:
            ai_teammate_username: Username of the AI teammate service account
        """
        self._ai_teammate_username = ai_teammate_username

    def should_process(self, payload: JiraWebhookPayload) -> WebhookProcessingResult:
        """
        Determine if the webhook should trigger story generation.

        Args:
            payload: Parsed Jira webhook payload

        Returns:
            WebhookProcessingResult with decision and reason
        """
        # Check if issue data is available
        if payload.issue is None:
            return WebhookProcessingResult(
                decision=ProcessingDecision.SKIP,
                reason="No issue data in payload",
            )

        # Check if this is an issue update event (skip if webhook_event is set and not update)
        if payload.webhook_event and payload.webhook_event != "jira:issue_updated":
            return WebhookProcessingResult(
                decision=ProcessingDecision.SKIP,
                reason=f"Event type '{payload.webhook_event}' is not supported",
            )

        # Check if the issue type is supported
        if payload.issue_type not in self.SUPPORTED_ISSUE_TYPES:
            return WebhookProcessingResult(
                decision=ProcessingDecision.SKIP,
                reason=f"Issue type '{payload.issue_type}' is not supported",
            )

        # Check if assigned to the AI teammate
        if payload.assignee_username != self._ai_teammate_username:
            return WebhookProcessingResult(
                decision=ProcessingDecision.SKIP,
                reason="Issue not assigned to AI teammate",
            )

        # Check if already processed (has ai_teammate label)
        if self.AI_TEAMMATE_LABEL in payload.issue.fields.labels:
            return WebhookProcessingResult(
                decision=ProcessingDecision.SKIP,
                reason="Issue already processed (has ai_teammate label)",
            )

        logger.info(
            f"Processing story {payload.issue_key}: '{payload.summary}'"
        )

        return WebhookProcessingResult(
            decision=ProcessingDecision.PROCESS,
            reason="Story assigned to AI teammate, ready for processing",
        )
