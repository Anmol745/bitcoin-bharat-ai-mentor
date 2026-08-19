import config
from .base import EmbeddingProvider


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """
    Production embedding provider using OpenAI text-embedding-3-small.
    Activate by setting EMBEDDING_PROVIDER = "openai" in config.py
    and setting OPENAI_API_KEY in backend/.env
    """

    def __init__(self):
        if not config.OPENAI_API_KEY:
            raise EnvironmentError(
                "OPENAI_API_KEY is not set. "
                "Add it to backend/.env before switching to the OpenAI provider."
            )
        from openai import OpenAI
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.model = "text-embedding-3-small"

    def embed(self, text: str) -> list[float]:
        response = self.client.embeddings.create(
            model=self.model,
            input=text
        )
        return response.data[0].embedding