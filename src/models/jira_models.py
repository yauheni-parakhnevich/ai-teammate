from typing import Any
from pydantic import BaseModel, Field


class JiraUser(BaseModel):
    """Jira user model (supports both Cloud and Server/DC)."""

    # Cloud uses accountId, Server/DC uses name/key
    account_id: str | None = Field(default=None, alias="accountId")
    name: str | None = None  # Server/DC username
    key: str | None = None  # Server/DC user key
    display_name: str | None = Field(default=None, alias="displayName")
    email_address: str | None = Field(default=None, alias="emailAddress")

    model_config = {"populate_by_name": True}

    @property
    def username(self) -> str | None:
        """Get username (Server/DC) or account_id (Cloud)."""
        return self.name or self.key or self.account_id


class JiraIssueFields(BaseModel):
    """Jira issue fields."""

    summary: str = ""
    # Server/DC uses string, Cloud uses ADF dict
    description: str | dict[str, Any] | None = None
    issuetype: dict[str, Any] = Field(default_factory=dict)
    assignee: JiraUser | None = None
    creator: JiraUser | None = None
    reporter: JiraUser | None = None
    labels: list[str] = Field(default_factory=list)

    model_config = {"populate_by_name": True}


class JiraIssue(BaseModel):
    """Jira issue model."""

    id: str | int
    key: str
    fields: JiraIssueFields

    model_config = {"populate_by_name": True}


class JiraWebhookPayload(BaseModel):
    """Jira webhook payload model."""

    webhook_event: str | None = Field(default=None, alias="webhookEvent")
    issue: JiraIssue | None = None
    user: JiraUser | None = None
    changelog: dict[str, Any] | None = None
    # Direct issue fields when payload is the issue itself
    id: str | int | None = None
    key: str | None = None
    fields: JiraIssueFields | None = None

    model_config = {"populate_by_name": True}

    def model_post_init(self, __context: Any) -> None:
        """Handle payload where the issue is the root object."""
        if self.issue is None and self.key is not None and self.fields is not None:
            # Payload is the issue itself, not wrapped in "issue" key
            self.issue = JiraIssue(id=self.id or 0, key=self.key, fields=self.fields)

    @property
    def issue_key(self) -> str:
        return self.issue.key

    @property
    def issue_type(self) -> str:
        return self.issue.fields.issuetype.get("name", "")

    @property
    def summary(self) -> str:
        return self.issue.fields.summary

    @property
    def assignee_username(self) -> str | None:
        """Get assignee username (works for both Cloud and Server/DC)."""
        if self.issue.fields.assignee:
            return self.issue.fields.assignee.username
        return None

    @property
    def creator_username(self) -> str | None:
        """Get creator username (works for both Cloud and Server/DC)."""
        if self.issue.fields.creator:
            return self.issue.fields.creator.username
        return None

    @property
    def reporter_username(self) -> str | None:
        """Get reporter username (works for both Cloud and Server/DC)."""
        if self.issue.fields.reporter:
            return self.issue.fields.reporter.username
        return None

    @property
    def description_text(self) -> str:
        """Extract plain text from description (handles both string and ADF)."""
        description = self.issue.fields.description
        if not description:
            return ""
        # Server/DC returns string, Cloud returns ADF dict
        if isinstance(description, str):
            return description
        return extract_text_from_adf(description)

    def is_assignment_change(self) -> bool:
        """Check if the webhook is for an assignment change."""
        if not self.changelog:
            return False
        # Handle webhook format with "items" directly
        items = self.changelog.get("items", [])
        if items:
            return any(item.get("field") == "assignee" for item in items)
        # Handle API format with "histories" containing "items"
        histories = self.changelog.get("histories") or []
        for history in histories:
            history_items = history.get("items", [])
            if any(item.get("field") == "assignee" for item in history_items):
                return True
        return False


def extract_text_from_adf(adf: dict[str, Any]) -> str:
    """
    Extract plain text from Atlassian Document Format.

    Args:
        adf: ADF document as a dictionary

    Returns:
        Plain text extracted from the document
    """
    if not adf:
        return ""

    text_parts: list[str] = []
    _extract_text_recursive(adf, text_parts)
    return "\n".join(text_parts)


def _extract_text_recursive(node: dict[str, Any], text_parts: list[str]) -> None:
    """Recursively extract text from ADF nodes."""
    if not isinstance(node, dict):
        return

    node_type = node.get("type")

    # Text nodes contain the actual text
    if node_type == "text":
        text = node.get("text", "")
        if text:
            text_parts.append(text)
        return

    # Process child content
    content = node.get("content", [])
    if isinstance(content, list):
        for child in content:
            _extract_text_recursive(child, text_parts)


def markdown_to_adf(markdown_text: str) -> dict[str, Any]:
    """
    Convert markdown text to basic Atlassian Document Format.

    This is a simplified converter that handles basic formatting.
    For complex markdown, consider using a proper parser.
    """
    lines = markdown_text.split("\n")
    content: list[dict[str, Any]] = []

    i = 0
    while i < len(lines):
        line = lines[i]

        # Handle headers
        if line.startswith("### "):
            content.append(_create_heading(line[4:], 3))
        elif line.startswith("## "):
            content.append(_create_heading(line[3:], 2))
        elif line.startswith("# "):
            content.append(_create_heading(line[2:], 1))
        # Handle bullet points
        elif line.strip().startswith("- ") or line.strip().startswith("* "):
            bullet_items = []
            while i < len(lines) and (
                lines[i].strip().startswith("- ")
                or lines[i].strip().startswith("* ")
            ):
                item_text = lines[i].strip()[2:]
                bullet_items.append(item_text)
                i += 1
            content.append(_create_bullet_list(bullet_items))
            continue
        # Handle code blocks
        elif line.strip().startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            content.append(_create_code_block("\n".join(code_lines)))
        # Handle regular paragraphs
        elif line.strip():
            content.append(_create_paragraph(line))

        i += 1

    return {"type": "doc", "version": 1, "content": content}


def _create_heading(text: str, level: int) -> dict[str, Any]:
    return {
        "type": "heading",
        "attrs": {"level": level},
        "content": [{"type": "text", "text": text}],
    }


def _create_paragraph(text: str) -> dict[str, Any]:
    return {
        "type": "paragraph",
        "content": [{"type": "text", "text": text}],
    }


def _create_bullet_list(items: list[str]) -> dict[str, Any]:
    list_items = []
    for item in items:
        list_items.append(
            {
                "type": "listItem",
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": item}],
                    }
                ],
            }
        )
    return {"type": "bulletList", "content": list_items}


def _create_code_block(code: str) -> dict[str, Any]:
    return {
        "type": "codeBlock",
        "content": [{"type": "text", "text": code}],
    }
