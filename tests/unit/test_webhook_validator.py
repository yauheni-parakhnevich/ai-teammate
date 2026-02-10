import pytest

from src.security.webhook_validator import WebhookValidator


class TestWebhookValidator:
    """Tests for WebhookValidator."""

    def test_validate_correct_api_key(self):
        """Test that correct API key is accepted."""
        validator = WebhookValidator("my-secret-key")
        assert validator.validate("my-secret-key")

    def test_validate_incorrect_api_key(self):
        """Test that incorrect API key is rejected."""
        validator = WebhookValidator("my-secret-key")
        assert not validator.validate("wrong-key")

    def test_validate_empty_header(self):
        """Test that empty header is rejected."""
        validator = WebhookValidator("my-secret-key")
        assert not validator.validate("")

    def test_validate_none_header(self):
        """Test that None header is rejected."""
        validator = WebhookValidator("my-secret-key")
        assert not validator.validate(None)

    def test_validate_empty_api_key(self):
        """Test that empty API key config rejects all."""
        validator = WebhookValidator("")
        assert not validator.validate("any-value")
