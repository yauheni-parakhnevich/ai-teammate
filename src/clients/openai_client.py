from openai import AsyncAzureOpenAI

from src.models.config import AzureOpenAIConfig


class AzureOpenAIClient:
    """Async client for Azure OpenAI."""

    def __init__(self, config: AzureOpenAIConfig):
        self._config = config
        self._client = AsyncAzureOpenAI(
            azure_endpoint=config.endpoint,
            api_key=config.api_key,
            api_version="2024-02-15-preview",
        )

    async def generate_story_description(
        self,
        story_title: str,
        current_description: str,
        project_context: str,
        story_template: str,
    ) -> str:
        """Generate a story description using the template and context."""
        system_prompt = f"""You are a technical business analyst helping to write user stories for a software development team.

## Project Context
{project_context}

## Story Template
{story_template}

Your task is to generate a complete user story description following the template above.
Use the project context to ensure consistency with the project's terminology, architecture, and conventions.

IMPORTANT: Output must use Jira Wiki Markup syntax (NOT Markdown). Key formatting rules:
- Headers: h1. h2. h3. (not # ## ###)
- Bold: *text* (not **text**)
- Italic: _text_ (not *text*)
- Bullet lists: * item (not - item)
- Numbered lists: # item (not 1. item)
- Code blocks: {{code}}...{{code}} (not ```)
- Inline code: {{{{code}}}} (not `code`)
- Links: [text|url] (not [text](url))
- Tables: ||header||header|| and |cell|cell|"""

        user_prompt = f"""Please generate a complete user story description for:

*Title:* {story_title}

*Current Description/Notes:*
{current_description if current_description else "No additional context provided."}

Generate a comprehensive story description following the template. Include acceptance criteria, technical considerations, and any relevant details based on the project context.
Remember to use Jira Wiki Markup syntax, not Markdown."""

        response = await self._client.chat.completions.create(
            model=self._config.deployment_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.7,
            max_tokens=2000,
        )

        return response.choices[0].message.content or ""
