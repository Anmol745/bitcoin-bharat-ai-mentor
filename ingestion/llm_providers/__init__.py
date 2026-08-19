from .base import LLMProvider
from .local_provider import LocalLLMProvider


def get_llm_provider(name: str) -> LLMProvider:
    if name == "local":
        return LocalLLMProvider()

    elif name == "ollama":                          # ← ADD THIS BLOCK
        from .ollama_provider import OllamaProvider
        import config
        return OllamaProvider(
            model=config.OLLAMA_MODEL,
            base_url=config.OLLAMA_BASE_URL,
        )

    elif name == "gemini":
        from .gemini_llm import GeminiLLMProvider
        return GeminiLLMProvider()

    elif name == "openai":
        from .openai_llm import OpenAILLMProvider
        return OpenAILLMProvider()

    elif name == "claude":
        from .claude_llm import ClaudeLLMProvider
        return ClaudeLLMProvider()

    raise ValueError(
        f"Unknown LLM provider: '{name}'. "
        f"Valid options: 'local', 'ollama', 'gemini', 'openai', 'claude'"
    )