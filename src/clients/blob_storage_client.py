from azure.storage.blob.aio import BlobServiceClient

from src.models.config import BlobStorageConfig


class BlobStorageClient:
    """Async client for Azure Blob Storage."""

    def __init__(self, config: BlobStorageConfig):
        self._config = config
        self._service_client = BlobServiceClient.from_connection_string(
            config.connection_string
        )

    async def read_blob_text(self, blob_name: str) -> str:
        """Read text content from a blob."""
        container_client = self._service_client.get_container_client(
            self._config.container_name
        )
        blob_client = container_client.get_blob_client(blob_name)
        download = await blob_client.download_blob()
        content = await download.readall()
        return content.decode("utf-8")

    async def read_project_context(self) -> str:
        """Read the project context file from blob storage."""
        return await self.read_blob_text(self._config.project_context_blob_name)

    async def read_story_template(self) -> str:
        """Read the story template file from blob storage."""
        return await self.read_blob_text(self._config.story_template_blob_name)

    async def close(self) -> None:
        """Close the blob service client."""
        await self._service_client.close()
