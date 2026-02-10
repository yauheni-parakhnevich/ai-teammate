import pytest

from src.models.jira_models import (
    JiraWebhookPayload,
    extract_text_from_adf,
    markdown_to_adf,
)


class TestJiraWebhookPayload:
    """Tests for JiraWebhookPayload model."""

    def test_parse_webhook_payload(self, sample_webhook_payload):
        """Test parsing a valid webhook payload."""
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)

        assert payload.issue_key == "PROJ-123"
        assert payload.issue_type == "Story"
        assert payload.summary == "Implement user authentication"
        assert payload.assignee_account_id == "ai-teammate-123"
        assert payload.creator_account_id == "creator-456"

    def test_is_assignment_change(self, sample_webhook_payload):
        """Test detection of assignment changes."""
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)
        assert payload.is_assignment_change()

    def test_is_not_assignment_change(self, sample_webhook_payload):
        """Test that non-assignment changes are not flagged."""
        sample_webhook_payload["changelog"]["items"] = [
            {"field": "summary", "from": "Old", "to": "New"}
        ]
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)
        assert not payload.is_assignment_change()

    def test_no_changelog(self, sample_webhook_payload):
        """Test handling of missing changelog."""
        sample_webhook_payload["changelog"] = None
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)
        assert not payload.is_assignment_change()

    def test_description_text_extraction(self, sample_webhook_payload):
        """Test extracting text from ADF description."""
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)
        assert "As a user, I want to log in" in payload.description_text

    def test_empty_description(self, sample_webhook_payload):
        """Test handling of empty description."""
        sample_webhook_payload["issue"]["fields"]["description"] = None
        payload = JiraWebhookPayload.model_validate(sample_webhook_payload)
        assert payload.description_text == ""


class TestExtractTextFromAdf:
    """Tests for extract_text_from_adf function."""

    def test_extract_text_from_adf(self, sample_adf_document):
        """Test extracting text from ADF document."""
        text = extract_text_from_adf(sample_adf_document)

        assert "User Story" in text
        assert "As a user, I want to" in text
        assert "log in" in text
        assert "First requirement" in text
        assert "Second requirement" in text

    def test_extract_text_empty_document(self):
        """Test extracting text from empty document."""
        assert extract_text_from_adf({}) == ""
        assert extract_text_from_adf(None) == ""

    def test_extract_text_simple_paragraph(self):
        """Test extracting text from simple paragraph."""
        adf = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": "Hello world"}],
                }
            ],
        }
        assert "Hello world" in extract_text_from_adf(adf)


class TestMarkdownToAdf:
    """Tests for markdown_to_adf function."""

    def test_convert_heading(self):
        """Test converting markdown headings."""
        markdown = "# Main Heading"
        adf = markdown_to_adf(markdown)

        assert adf["type"] == "doc"
        assert adf["version"] == 1
        assert len(adf["content"]) == 1
        assert adf["content"][0]["type"] == "heading"
        assert adf["content"][0]["attrs"]["level"] == 1
        assert adf["content"][0]["content"][0]["text"] == "Main Heading"

    def test_convert_bullet_list(self):
        """Test converting markdown bullet list."""
        markdown = "- Item 1\n- Item 2\n- Item 3"
        adf = markdown_to_adf(markdown)

        assert len(adf["content"]) == 1
        bullet_list = adf["content"][0]
        assert bullet_list["type"] == "bulletList"
        assert len(bullet_list["content"]) == 3

    def test_convert_paragraph(self):
        """Test converting markdown paragraph."""
        markdown = "This is a simple paragraph."
        adf = markdown_to_adf(markdown)

        assert adf["content"][0]["type"] == "paragraph"
        assert adf["content"][0]["content"][0]["text"] == "This is a simple paragraph."

    def test_convert_code_block(self):
        """Test converting markdown code block."""
        markdown = "```\ncode here\n```"
        adf = markdown_to_adf(markdown)

        code_block = adf["content"][0]
        assert code_block["type"] == "codeBlock"
        assert "code here" in code_block["content"][0]["text"]

    def test_convert_mixed_content(self):
        """Test converting mixed markdown content."""
        markdown = """# Title

This is a paragraph.

## Subtitle

- First item
- Second item
"""
        adf = markdown_to_adf(markdown)

        # Should have: heading, paragraph, heading, bullet list
        assert len(adf["content"]) >= 4
