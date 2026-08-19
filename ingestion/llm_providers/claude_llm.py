import config
from .base import LLMProvider


class ClaudeLLMProvider(LLMProvider):
    """
    LLM provider using Anthropic Claude (claude-sonnet-4-6).
    Activate by setting LLM_PROVIDER = "claude" in config.py
    and setting ANTHROPIC_API_KEY in backend/.env.
    Install: pip install anthropic
    Note: keep EMBEDDING_PROVIDER = "local" or "openai" — Claude has no embedding model.
    """

    def __init__(self):
        if not config.ANTHROPIC_API_KEY:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY is not set. "
                "Add it to backend/.env before switching to the Claude provider."
            )
        import anthropic
        self.client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.model = "claude-sonnet-4-6"

    def generate_answer(self, prompt: dict) -> str:
        if not prompt["has_context"]:
            return (
                "I don't have enough in Bitcoin Bharat's material to answer "
                "this confidently yet. Try asking about Bitcoin basics, wallets, "
                "or how money works — those topics I can teach well right now."
            )

        context_text = "\n\n".join(
            f"[Source: {c['source']}]\n{c['text']}"
            for c in prompt["context_chunks"]
        )

        user_content = (
            f"Context from Bitcoin Bharat:\n{context_text}\n\n"
            f"Question: {prompt['query']}\n\n"
            f"Answer as a patient Bitcoin educator using only the context above. "
            f"Format: Direct Answer → Explanation → Example if available → Key Takeaway."
        )

        # Build messages, including conversation history if present
        messages = []
        for turn in prompt.get("history", []):
            messages.append({
                "role": turn["role"],
                "content": turn["content"]
            })
        messages.append({"role": "user", "content": user_content})

        response = self.client.messages.create(
            model=self.model,
            max_tokens=600,
            system=prompt["system"],
            messages=messages,
        )
        return response.content[0].text