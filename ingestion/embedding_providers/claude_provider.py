# NOTE: Anthropic (Claude) does not provide its own embedding model.
# The standard approach when using Claude as the LLM is to keep
# OpenAI or a local model for embeddings. This file documents that
# clearly so there's no confusion when Claude LLM is activated.
#
# To use Claude as LLM + embeddings together:
#   EMBEDDING_PROVIDER = "openai"   (or "local")
#   LLM_PROVIDER = "claude"
#
# This file intentionally raises a clear error rather than silently failing.

from .base import EmbeddingProvider


class ClaudeEmbeddingProvider(EmbeddingProvider):
    def __init__(self):
        raise NotImplementedError(
            "Claude (Anthropic) does not provide an embedding model. "
            "Set EMBEDDING_PROVIDER to 'openai' or 'local' when using Claude as your LLM. "
            "See config.py for the correct combination."
        )

    def embed(self, text: str) -> list[float]:
        raise NotImplementedError