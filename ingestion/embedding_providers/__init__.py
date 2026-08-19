from .base import EmbeddingProvider
from .local_provider import LocalEmbeddingProvider


def get_embedding_provider(name: str) -> EmbeddingProvider:
    if name == "local":
        return LocalEmbeddingProvider()
    elif name == "openai":
        from .openai_provider import OpenAIEmbeddingProvider
        return OpenAIEmbeddingProvider()
    elif name == "gemini":
        from .gemini_provider import GeminiEmbeddingProvider
        return GeminiEmbeddingProvider()
    elif name == "claude":
        from .claude_provider import ClaudeEmbeddingProvider
        return ClaudeEmbeddingProvider()
    raise ValueError(
        f"Unknown embedding provider: '{name}'. "
        f"Valid options: 'local', 'openai', 'gemini'"
    )