from __future__ import annotations
from abc import ABC, abstractmethod
import os
from openai import AzureOpenAI


class BaseEmbedder(ABC):
    dimension: int = 1536

    @abstractmethod
    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


class AzureEmbedder(BaseEmbedder):
    def __init__(self, endpoint: str, api_key: str, deployment: str,
                 api_version: str = "2024-02-01", dimensions: int | None = None):
        self._client = AzureOpenAI(
            azure_endpoint=endpoint,
            api_key=api_key,
            api_version=api_version,
        )
        self._deployment = deployment
        # Unset: the model's native size (1536 for text-embedding-3-small). Set it to shorten a larger
        # model's vectors (text-embedding-3-* only). The search index is rebuilt to this size on every ingest.
        self._dimensions = dimensions
        self.dimension = dimensions or 1536

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        extra = {"dimensions": self._dimensions} if self._dimensions else {}
        response = self._client.embeddings.create(input=texts, model=self._deployment, **extra)
        return [item.embedding for item in response.data]


def make_embedder() -> AzureEmbedder:
    return AzureEmbedder(
        endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_KEY"],
        # Model settings: see docs/model-lifecycle.md before changing any of these.
        deployment=os.environ.get("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small"),
        api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-02-01"),
        dimensions=int(os.environ["AZURE_OPENAI_EMBEDDING_DIMENSIONS"]) if os.environ.get("AZURE_OPENAI_EMBEDDING_DIMENSIONS") else None,
    )
