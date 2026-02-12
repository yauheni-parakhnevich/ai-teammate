from openai import AsyncAzureOpenAI
from agents import Agent, Runner, ModelSettings
from agents.mcp import MCPServerSse
from agents.models.openai_chatcompletions import OpenAIChatCompletionsModel

from src.models.config import AzureOpenAIConfig, McpConfig, ConfluenceConfig


class AzureOpenAIClient:
    """Async client for Azure OpenAI using the Agents SDK with MCP Atlassian."""

    def __init__(
        self,
        config: AzureOpenAIConfig,
        mcp_config: McpConfig,
        confluence_config: ConfluenceConfig,
    ):
        self._config = config
        self._mcp_config = mcp_config
        self._confluence_config = confluence_config
        self._azure_client = AsyncAzureOpenAI(
            azure_endpoint=config.endpoint,
            api_key=config.api_key,
            api_version=config.api_version,
        )
        self._model = OpenAIChatCompletionsModel(
            model=config.deployment_name,
            openai_client=self._azure_client,
        )

    async def generate_and_update_story(
        self,
        issue_key: str,
        reporter_username: str | None = None,
    ) -> str:
        """
        Generate and update a story using MCP Atlassian tools.

        The agent autonomously:
        1. Fetches project context from Confluence
        2. Fetches story template from Confluence
        3. Fetches the Jira issue details
        4. Generates a description based on the template
        5. Updates the Jira issue (description + label)
        6. Reassigns to reporter if provided

        Args:
            issue_key: Jira issue key (e.g., "PROJ-123")
            reporter_username: Optional username to reassign the issue to

        Returns:
            Summary of actions taken by the agent
        """
        instructions = self._build_mcp_instructions(reporter_username)

        async with MCPServerSse(
            name="atlassian",
            params={"url": self._mcp_config.sse_url},
        ) as atlassian_server:
            agent = Agent(
                name="StoryWriter",
                instructions=instructions,
                model=self._model,
                mcp_servers=[atlassian_server],
                model_settings=ModelSettings(
                    temperature=0.7,
                    max_tokens=4000,
                ),
            )
            result = await Runner.run(agent, f"Process issue {issue_key}")
            return result.final_output or ""

    def _build_mcp_instructions(
        self,
        reporter_username: str | None = None,
    ) -> str:
        """Build instructions for the MCP-enabled agent."""
        reassign_instruction = ""
        if reporter_username:
            reassign_instruction = f"""
### Step 7: Reassign to Reporter
Reassign the issue to the reporter using jira_update_issue with these EXACT parameters:
- issue_key: the issue key
- fields: {{"assignee": {{"name": "{reporter_username}"}}}}
"""

        return f"""You are a technical business analyst helping to write user stories for a software development team.

## Your Task
You have access to MCP Atlassian tools for both Confluence and Jira. Follow these steps exactly:

### Step 1: Fetch Project Context from Confluence
Call confluence_get_page with page_id="{self._confluence_config.project_context_page_id}" to get the project context.
This contains project terminology, architecture, and conventions you must follow.

### Step 2: Fetch Story Template from Confluence
Call confluence_get_page with page_id="{self._confluence_config.story_template_page_id}" to get the story template.
This is the template format you must follow when writing the user story.

### Step 3: Fetch the Jira Issue
Call jira_get_issue with the issue_key parameter to fetch the current issue details (title, description, labels).

### Step 4: Generate the User Story Description
Generate a complete user story description following the template from Step 2, using:
- The issue's current title (summary)
- Any existing description or notes
- The project context from Step 1 for terminology and conventions

IMPORTANT: The description must use Jira Wiki Markup syntax (NOT Markdown):
- Headers: h1. h2. h3. (not # ## ###)
- Bold: *text* (not **text**)
- Italic: _text_ (not *text*)
- Bullet lists: * item (not - item)
- Numbered lists: # item (not 1. item)
- Code blocks: {{{{code}}}}...{{{{code}}}} (not ```)
- Inline code: {{{{{{{{code}}}}}}}} (not `code`)
- Links: [text|url] (not [text](url))

### Step 5: Update the Jira Issue Description
Call jira_update_issue with these EXACT parameters:
- issue_key: the issue key
- fields: {{"description": "<your generated description>"}}

### Step 6: Add the "ai_teammate" Label
From the issue data you fetched in Step 3, get the current labels array.
Create a new labels array that includes all existing labels PLUS "ai_teammate".
Call jira_update_issue with:
- issue_key: the issue key
- fields: {{"labels": ["existing_label1", "existing_label2", "ai_teammate"]}}

IMPORTANT: You must include ALL existing labels in the array, not just the new one, otherwise existing labels will be removed.
{reassign_instruction}
### Step 8: Add Summary Comment
Add a comment to the issue summarizing the actions taken. Call jira_add_comment with:
- issue_key: the issue key
- body: A summary comment in Jira Wiki Markup format that includes:
  * A header: "h3. AI Teammate Summary"
  * What was done: description generated, label added, reassigned (if applicable)
  * A note that the story was generated based on project context and template from Confluence
  * A reminder to review and adjust as needed

Example comment format:
{{{{noformat}}}}
h3. AI Teammate Summary

*Actions completed:*
* Generated user story description based on project context and template
* Added "ai_teammate" label
* Reassigned to reporter

_Please review the generated content and adjust as needed._
{{{{noformat}}}}

### Step 9: Return Summary
Return a brief summary of what you did, including:
- The issue key processed
- Confirmation that description was updated
- Confirmation that label was added
- Confirmation that comment was added
- Any issues encountered

Always complete all steps. If any step fails, report the error clearly."""
