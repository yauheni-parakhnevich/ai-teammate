import pytest


@pytest.fixture
def sample_webhook_payload() -> dict:
    """Sample Jira webhook payload for testing (Server/DC format)."""
    return {
        "webhookEvent": "jira:issue_updated",
        "issue": {
            "id": "10001",
            "key": "PROJ-123",
            "fields": {
                "summary": "Implement user authentication",
                "description": "As a user, I want to log in",
                "issuetype": {"name": "Story"},
                "assignee": {
                    "name": "ai-teammate",
                    "key": "ai-teammate",
                    "displayName": "AI Teammate",
                    "emailAddress": "ai-teammate@example.com",
                },
                "creator": {
                    "name": "jdoe",
                    "key": "jdoe",
                    "displayName": "John Doe",
                    "emailAddress": "john.doe@example.com",
                },
                "labels": [],
            },
        },
        "user": {
            "name": "jsmith",
            "displayName": "Jane Smith",
        },
        "changelog": {
            "items": [
                {
                    "field": "assignee",
                    "fieldtype": "jira",
                    "from": None,
                    "fromString": None,
                    "to": "ai-teammate",
                    "toString": "AI Teammate",
                }
            ]
        },
    }


@pytest.fixture
def sample_adf_document() -> dict:
    """Sample Atlassian Document Format document."""
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "heading",
                "attrs": {"level": 2},
                "content": [{"type": "text", "text": "User Story"}],
            },
            {
                "type": "paragraph",
                "content": [
                    {"type": "text", "text": "As a user, I want to "},
                    {"type": "text", "text": "log in", "marks": [{"type": "strong"}]},
                    {"type": "text", "text": " to the system."},
                ],
            },
            {
                "type": "bulletList",
                "content": [
                    {
                        "type": "listItem",
                        "content": [
                            {
                                "type": "paragraph",
                                "content": [
                                    {"type": "text", "text": "First requirement"}
                                ],
                            }
                        ],
                    },
                    {
                        "type": "listItem",
                        "content": [
                            {
                                "type": "paragraph",
                                "content": [
                                    {"type": "text", "text": "Second requirement"}
                                ],
                            }
                        ],
                    },
                ],
            },
        ],
    }
