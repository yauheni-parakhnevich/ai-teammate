import base64
import httpx
from typing import Any

from src.models.config import JiraConfig


class JiraClient:
    """Async client for Jira REST API."""

    def __init__(self, config: JiraConfig):
        self._config = config
        self._base_url = config.base_url.rstrip("/")
        self._auth_header = self._create_auth_header()

    def _create_auth_header(self) -> str:
        credentials = f"{self._config.email}:{self._config.api_token}"
        encoded = base64.b64encode(credentials.encode()).decode()
        return f"Basic {encoded}"

    def _get_headers(self) -> dict[str, str]:
        return {
            "Authorization": self._auth_header,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def get_issue(self, issue_key: str) -> dict[str, Any]:
        """Fetch issue details by key."""
        url = f"{self._base_url}/rest/api/3/issue/{issue_key}"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self._get_headers())
            response.raise_for_status()
            return response.json()

    async def update_issue_description(
        self, issue_key: str, description_adf: dict[str, Any]
    ) -> None:
        """Update issue description using Atlassian Document Format."""
        url = f"{self._base_url}/rest/api/3/issue/{issue_key}"
        payload = {"fields": {"description": description_adf}}
        async with httpx.AsyncClient() as client:
            response = await client.put(
                url, headers=self._get_headers(), json=payload
            )
            response.raise_for_status()

    async def add_label(self, issue_key: str, label: str) -> None:
        """Add a label to an issue."""
        url = f"{self._base_url}/rest/api/3/issue/{issue_key}"
        payload = {"update": {"labels": [{"add": label}]}}
        async with httpx.AsyncClient() as client:
            response = await client.put(
                url, headers=self._get_headers(), json=payload
            )
            response.raise_for_status()

    async def add_comment(self, issue_key: str, comment_text: str) -> None:
        """Add a comment to an issue in ADF format."""
        url = f"{self._base_url}/rest/api/3/issue/{issue_key}/comment"
        comment_adf = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": comment_text}],
                }
            ],
        }
        payload = {"body": comment_adf}
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url, headers=self._get_headers(), json=payload
            )
            response.raise_for_status()

    async def assign_issue(self, issue_key: str, account_id: str) -> None:
        """Assign issue to a user by account ID."""
        url = f"{self._base_url}/rest/api/3/issue/{issue_key}/assignee"
        payload = {"accountId": account_id}
        async with httpx.AsyncClient() as client:
            response = await client.put(
                url, headers=self._get_headers(), json=payload
            )
            response.raise_for_status()
