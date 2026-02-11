import pytest

from src.models.jira_models import JiraWebhookPayload
from src.services.webhook_processor import (
    WebhookProcessor,
    ProcessingDecision,
)


class TestWebhookProcessor:
    """Tests for WebhookProcessor."""

    @pytest.fixture
    def processor(self):
        """Create a WebhookProcessor instance."""
        return WebhookProcessor(ai_teammate_username="ai-teammate")

    def test_should_process_valid_story(self, processor, sample_webhook_payload):
        """Test that valid story assignment is processed."""
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)
        result = processor.should_process(payload)

        assert result.decision == ProcessingDecision.PROCESS

    def test_skip_non_update_event(self, processor, sample_webhook_payload):
        """Test that non-update events are skipped."""
        sample_webhook_payload["webhookEvent"] = "jira:issue_created"
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)
        result = processor.should_process(payload)

        assert result.decision == ProcessingDecision.SKIP
        assert "not supported" in result.reason

    def test_process_without_assignment_change(self, processor, sample_webhook_payload):
        """Test that issues are processed even without assignment change in changelog."""
        sample_webhook_payload["changelog"]["items"] = [
            {"field": "summary", "from": "Old", "to": "New"}
        ]
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)
        result = processor.should_process(payload)

        # Should still process if assigned to AI teammate
        assert result.decision == ProcessingDecision.PROCESS

    def test_skip_non_story_type(self, processor, sample_webhook_payload):
        """Test that non-Story issue types are skipped."""
        sample_webhook_payload["issue"]["fields"]["issuetype"]["name"] = "Bug"
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)
        result = processor.should_process(payload)

        assert result.decision == ProcessingDecision.SKIP
        assert "Bug" in result.reason

    def test_skip_not_assigned_to_ai_teammate(self, processor, sample_webhook_payload):
        """Test that issues not assigned to AI teammate are skipped."""
        sample_webhook_payload["issue"]["fields"]["assignee"]["name"] = "other-user"
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)
        result = processor.should_process(payload)

        assert result.decision == ProcessingDecision.SKIP
        assert "not assigned" in result.reason.lower()

    def test_skip_already_processed(self, processor, sample_webhook_payload):
        """Test that already processed issues are skipped."""
        sample_webhook_payload["issue"]["fields"]["labels"] = ["ai_teammate"]
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)
        result = processor.should_process(payload)

        assert result.decision == ProcessingDecision.SKIP
        assert "already processed" in result.reason.lower()

    def test_skip_no_assignee(self, processor, sample_webhook_payload):
        """Test that issues without assignee are skipped."""
        sample_webhook_payload["issue"]["fields"]["assignee"] = None
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)
        result = processor.should_process(payload)

        assert result.decision == ProcessingDecision.SKIP
