import config
from .base import EmbeddingProvider


class GeminiEmbeddingProvider(EmbeddingProvider):
    """
    Embedding provider using Google Gemini embedding model.
    Activate by setting EMBEDDING_PROVIDER = "gemini" in config.py
    and setting GEMINI_API_KEY in backend/.env.
    Install: pip install google-generativeai
    """

    def __init__(self):
        if not config.GEMINI_API_KEY:
            raise EnvironmentError(
                "GEMINI_API_KEY is not set. "
                "Add it to backend/.env before switching to the Gemini provider."
            )
        import google.generativeai as genai
        genai.configure(api_key=config.GEMINI_API_KEY)
        self.genai = genai
        self.model = "models/embedding-001"

    def embed(self, text: str) -> list[float]:
        result = self.genai.embed_content(
            model=self.model,
            content=text,
            task_type="retrieval_query"
        )
        return result["embedding"]