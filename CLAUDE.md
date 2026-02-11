# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Azure Function (Python V2) that processes Jira webhooks when user stories are assigned to an AI teammate service account. Uses Azure OpenAI to generate story descriptions based on templates and project context stored in Azure Blob Storage.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run locally
func start

# Run all tests
pytest

# Run a single test file
pytest tests/unit/test_webhook_validator.py

# Run a specific test
pytest tests/unit/test_webhook_validator.py::TestWebhookValidator::test_validate_correct_api_key
```

## Architecture

**Request Flow:**
1. `function_app.py` - HTTP trigger at `/api/jira-webhook` validates `X-Webhook-Secret` header
2. `WebhookProcessor` - Filters events (only Story type, assigned to AI teammate, not already processed)
3. `StoryGeneratorService` - Orchestrates: reads templates from blob → generates with OpenAI → updates Jira

**Key Components:**
- `src/clients/` - Async API clients (Jira REST API, Azure OpenAI, Blob Storage)
- `src/services/` - Business logic (webhook filtering, story generation orchestration)
- `src/models/jira_models.py` - Pydantic models for webhook payloads, includes ADF↔Markdown conversion
- `src/security/webhook_validator.py` - API key header validation

**Data Formats:**
- Jira uses Atlassian Document Format (ADF) for descriptions - see `markdown_to_adf()` and `extract_text_from_adf()`

## Configuration

Copy `local.settings.json.example` to `local.settings.json` and configure:
- Jira: `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `JIRA_WEBHOOK_SECRET`
- Azure OpenAI: `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT_NAME`
- Blob Storage: `AZURE_STORAGE_CONNECTION_STRING`, `BLOB_CONTAINER_NAME`
- Optional: `AI_TEAMMATE_ACCOUNT_ID` (defaults to JIRA_EMAIL)
