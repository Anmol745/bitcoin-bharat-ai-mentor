from sentence_transformers import SentenceTransformer
from .base import EmbeddingProvider

class LocalEmbeddingProvider(EmbeddingProvider):
    def __init__(self):
        # Downloads once (~80MB), then runs fully offline.
        self.model = SentenceTransformer("all-MiniLM-L6-v2")

    def embed(self, text: str) -> list[float]:
        return self.model.encode(text).tolist()