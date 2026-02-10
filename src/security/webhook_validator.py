import hmac


class WebhookValidator:
    """Validates Jira webhooks using a shared API key header."""

    def __init__(self, api_key: str):
        self._api_key = api_key

    def validate(self, header_value: str | None) -> bool:
        """
        Validate the webhook API key header.

        Args:
            header_value: Value from the custom header (e.g., X-Webhook-Secret)

        Returns:
            True if the header value matches the expected API key
        """
        if not header_value or not self._api_key:
            return False

        return hmac.compare_digest(header_value, self._api_key)
