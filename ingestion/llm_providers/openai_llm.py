import config
from .base import LLMProvider


class OpenAILLMProvider(LLMProvider):
    """
    LLM provider using OpenAI GPT-4o.
    Activate by setting LLM_PROVIDER = "openai" in config.py
    and setting OPENAI_API_KEY in backend/.env.
    """

    def __init__(self):
        if not config.OPENAI_API_KEY:
            raise EnvironmentError(
                "OPENAI_API_KEY is not set. "
                "Add it to backend/.env before switching to the OpenAI provider."
            )
        from openai import OpenAI
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.model = "gpt-4o"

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

        # Build messages array, optionally including conversation history
        messages = [{"role": "system", "content": prompt["system"]}]

        for turn in prompt.get("history", []):
            messages.append({
                "role": turn["role"],
                "content": turn["content"]
            })

        user_content = (
            f"Context from Bitcoin Bharat:\n{context_text}\n\n"
            f"Question: {prompt['query']}\n\n"
            f"Answer as a patient Bitcoin educator. "
            f"Use only the provided context. "
            f"Format: Direct Answer → Explanation → Example if available → Key Takeaway."
        )
        messages.append({"role": "user", "content": user_content})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.3,    # low temp = consistent, factual, not creative
            max_tokens=600,
        )
        return response.choices[0].message.content