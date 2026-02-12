# AI Teammate

An Azure Functions Python application that integrates with Jira and Confluence via MCP (Model Context Protocol) and Azure OpenAI to automatically generate user story descriptions using AI agents.

## Features

- **MCP Atlassian Integration**: Uses MCP Atlassian server for both Jira and Confluence operations via SSE transport
- **Azure OpenAI Agents**: Leverages OpenAI Agents SDK for intelligent story generation
- **Confluence Templates**: Fetches project context and story templates from Confluence pages
- **Webhook Support**: Handles incoming Jira webhooks for event-driven processing
- **Security**: Webhook secret validation for secure communication

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│  Docker Container (mcp-atlassian)                               │
│  ghcr.io/sooperset/mcp-atlassian:latest                        │
│  --transport sse --port 9000                                    │
│  Exposes: http://localhost:9000/sse                            │
│                                                                 │
│  Provides tools:                                                │
│  - confluence_get_page (fetch templates)                        │
│  - jira_get_issue                                               │
│  - jira_update_issue                                            │
└─────────────────────────────────────────────────────────────────┘
                              ▲
                              │ SSE connection
                              │
┌─────────────────────────────────────────────────────────────────┐
│  Azure Function                                                  │
│  StoryGeneratorService → OpenAIClient                           │
│                              ↓                                   │
│                    Agent with MCPServerSse                       │
│                      ├── confluence_get_page (context)          │
│                      ├── confluence_get_page (template)         │
│                      ├── jira_get_issue                         │
│                      └── jira_update_issue                      │
└─────────────────────────────────────────────────────────────────┘
```

## Project Structure

```
src/
├── clients/           # External service clients
│   └── openai_client.py      # MCP-enabled AI agent
├── models/            # Data models and configurations
│   ├── config.py
│   └── jira_models.py
├── security/          # Security utilities
│   └── webhook_validator.py
└── services/          # Business logic
    ├── story_generator.py
    └── webhook_processor.py
tests/                 # Unit tests
docker-compose.yml     # MCP Atlassian server
```

## Prerequisites

- Python 3.10 or higher
- Azure Functions Core Tools
- Docker and Docker Compose
- Atlassian Cloud account (Jira + Confluence) with API token

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd ai-teammate
```

2. Create and activate a virtual environment:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Copy and configure environment variables:
```bash
cp local.settings.json.example local.settings.json
```

Edit `local.settings.json` with your values (see Configuration section below).

## MCP Atlassian Server Setup

The application uses the MCP Atlassian server running in Docker to interact with both Jira and Confluence. This provides tools for fetching Confluence pages and managing Jira issues.

### Option 1: Using Docker Compose (Recommended)

1. Create a `.env` file with your Atlassian credentials:
```bash
# Jira Configuration
JIRA_URL=https://your-company.atlassian.net
JIRA_USERNAME=your.email@company.com
JIRA_API_TOKEN=your_api_token

# Confluence Configuration
CONFLUENCE_URL=https://your-company.atlassian.net/wiki
CONFLUENCE_USERNAME=your.email@company.com
CONFLUENCE_API_TOKEN=your_api_token
```

2. Start the MCP server:
```bash
docker-compose up -d mcp-atlassian
```

3. Verify it's running:
```bash
docker-compose logs mcp-atlassian
curl http://localhost:9000/sse
```

### Option 2: Using Docker Run

```bash
docker run -d --name mcp-atlassian \
  -p 9000:9000 \
  -e JIRA_URL="https://your-company.atlassian.net" \
  -e JIRA_USERNAME="your.email@company.com" \
  -e JIRA_API_TOKEN="your_api_token" \
  -e CONFLUENCE_URL="https://your-company.atlassian.net/wiki" \
  -e CONFLUENCE_USERNAME="your.email@company.com" \
  -e CONFLUENCE_API_TOKEN="your_api_token" \
  ghcr.io/sooperset/mcp-atlassian:latest \
  --transport sse --port 9000
```

### Stopping the MCP Server

```bash
# Using Docker Compose
docker-compose down

# Using Docker Run
docker stop mcp-atlassian && docker rm mcp-atlassian
```

## Confluence Setup

Create two Confluence pages for the AI agent to use:

### 1. Project Context Page

Create a Confluence page containing project information:
- Project terminology and naming conventions
- Architecture overview
- Technology stack
- Team conventions

Note the page ID from the URL (e.g., `https://your-company.atlassian.net/wiki/spaces/PROJ/pages/123456789/Project+Context` → page ID is `123456789`)

### 2. Story Template Page

Create a Confluence page with your user story template format. The agent will follow this structure when generating stories.

Example template:
```
h2. Description
[Brief description of the feature]

h2. Acceptance Criteria
* Criterion 1
* Criterion 2

h2. Technical Notes
[Implementation details]
```

## Configuration

### Environment Variables

Configure in `local.settings.json`:

| Variable | Description | Required |
|----------|-------------|----------|
| `JIRA_WEBHOOK_SECRET` | Secret for validating incoming webhooks | Yes |
| `AI_TEAMMATE_USERNAME` | Jira username that triggers processing | Yes |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL | Yes |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI API key | Yes |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | Model deployment name (e.g., "gpt-4") | Yes |
| `AZURE_OPENAI_API_VERSION` | API version (default: "2024-08-01-preview") | No |
| `CONFLUENCE_PROJECT_CONTEXT_PAGE_ID` | Confluence page ID for project context | Yes |
| `CONFLUENCE_STORY_TEMPLATE_PAGE_ID` | Confluence page ID for story template | Yes |
| `MCP_ATLASSIAN_SSE_URL` | MCP server SSE endpoint (default: "http://localhost:9000/sse") | No |

### Example local.settings.json

```json
{
  "IsEncrypted": false,
  "Values": {
    "AzureWebJobsStorage": "UseDevelopmentStorage=true",
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "JIRA_WEBHOOK_SECRET": "your-webhook-secret",
    "AI_TEAMMATE_USERNAME": "ai_teammate",
    "AZURE_OPENAI_ENDPOINT": "https://your-resource.openai.azure.com",
    "AZURE_OPENAI_API_KEY": "your-openai-api-key",
    "AZURE_OPENAI_DEPLOYMENT_NAME": "gpt-4",
    "CONFLUENCE_PROJECT_CONTEXT_PAGE_ID": "123456789",
    "CONFLUENCE_STORY_TEMPLATE_PAGE_ID": "987654321",
    "MCP_ATLASSIAN_SSE_URL": "http://localhost:9000/sse"
  }
}
```

### Finding Confluence Page IDs

1. Navigate to the Confluence page
2. Look at the URL: `https://your-company.atlassian.net/wiki/spaces/SPACE/pages/PAGE_ID/Page+Title`
3. The numeric value after `/pages/` is the page ID

Alternatively, use the Confluence REST API:
```bash
curl -u email@company.com:API_TOKEN \
  "https://your-company.atlassian.net/wiki/rest/api/content?title=Page+Title&spaceKey=SPACE"
```

### Atlassian API Token

To create an Atlassian API token:

1. Go to https://id.atlassian.com/manage-profile/security/api-tokens
2. Click "Create API token"
3. Give it a label and copy the token
4. Use this token for both Jira and Confluence (same Atlassian account)

## Running Locally

1. Start the MCP Atlassian server:
```bash
docker-compose up -d mcp-atlassian
```

2. Start the Azure Functions host:
```bash
func start
```

The function will be available at `http://localhost:7071/api/jira-webhook`

## Running Tests

Execute the test suite:

```bash
pytest
```

Run with verbose output:

```bash
pytest -v
```

Run a specific test file:

```bash
pytest tests/unit/test_openai_client.py
```

## How It Works

1. **Webhook Received**: Jira sends a webhook when an issue is updated
2. **Validation**: The function validates the webhook secret header
3. **Filtering**: Checks if the issue is a Story assigned to the AI teammate
4. **Processing**: The AI agent:
   - Fetches project context from Confluence via MCP `confluence_get_page`
   - Fetches story template from Confluence via MCP `confluence_get_page`
   - Fetches issue details via MCP `jira_get_issue`
   - Generates a description following the template (Jira Wiki Markup)
   - Updates the issue via MCP `jira_update_issue`
   - Adds the `ai_teammate` label
   - Reassigns to the original reporter

## Jira Webhook Setup

Configure a webhook in Jira to trigger the function:

1. Go to Jira Settings → System → Webhooks
2. Create a new webhook:
   - URL: `https://your-function-app.azurewebsites.net/api/jira-webhook`
   - Events: Issue updated
   - Add header: `X-Webhook-Secret: your-webhook-secret`

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues, questions, or suggestions, please open an issue on the repository.
