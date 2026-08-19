"""
OllamaProvider — updated with general AI fallback support.
"""

import requests
from .base import LLMProvider


PROMPT_TEMPLATE = """You are Bitcoin Bharat AI Mentor. Answer using ONLY the context below.
If the answer is not in the context, say: "I don't have this in Bitcoin Bharat's material yet."
Be concise (under 120 words). Use markdown. No financial advice.
{language_instruction}

CONTEXT:
{context}

QUESTION: {question}
ANSWER:"""


GENERAL_PROMPT_TEMPLATE = """You are a helpful educational assistant.
Answer clearly and concisely (under 120 words). Use markdown. Be beginner-friendly.
{language_instruction}

QUESTION: {question}
ANSWER:"""


def _lang_instruction(language: str) -> str:
    if language == "hi":
        return (
            "IMPORTANT: Reply in simple Hindi or Hinglish. "
            "Avoid formal Sanskrit words. Write the way Indian people naturally speak."
        )
    return "Reply in English."


class OllamaProvider(LLMProvider):

    def __init__(self, model: str, base_url: str):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._url = f"{self.base_url}/api/generate"

    def generate_answer(self, prompt: dict) -> str:
        """Level 1 — Bitcoin Bharat context answer."""

        if not prompt.get("has_context"):
            lang = prompt.get("language", "en")

            if lang == "hi":
                return (
                    "Yeh information abhi Bitcoin Bharat ke articles mein nahi hai. "
                    "Bitcoin basics, wallets, ya self-custody ke baare mein poochein."
                )

            return (
                "I don't have this in Bitcoin Bharat's material yet. "
                "Try asking about Bitcoin basics, wallets, or self-custody."
            )

        language_instruction = _lang_instruction(
            prompt.get("language", "en")
        )

        full_prompt = PROMPT_TEMPLATE.format(
            context=prompt["context"],
            question=prompt["query"],
            language_instruction=language_instruction,
        )

        return self._call_ollama(full_prompt)

    def generate_general_answer(
        self,
        question: str,
        language: str = "en",
    ) -> str:
        """Level 2 — general knowledge fallback."""

        full_prompt = GENERAL_PROMPT_TEMPLATE.format(
            question=question,
            language_instruction=_lang_instruction(language),
        )

        return self._call_ollama(full_prompt)

    def _call_ollama(self, full_prompt: str) -> str:
        """Shared HTTP call to Ollama."""

        try:
            res = requests.post(
                self._url,
                json={
                    "model": self.model,
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,
                        "num_predict": 800,
                        "top_p": 0.9,
                    },
                },
                timeout=120,
            )

            res.raise_for_status()

            return res.json().get("response", "").strip()

        except requests.exceptions.ConnectionError:
            return (
                "I can't reach the local AI model. "
                "Please run `ollama serve` in a terminal and try again."
            )

        except requests.exceptions.Timeout:
            return (
                "The model took too long to respond. "
                "Try a shorter question or restart Ollama."
            )

        except requests.exceptions.HTTPError as e:
            return (
                f"Ollama returned an error ({e.response.status_code}). "
                "Is gemma2:2b pulled? Run: ollama pull gemma2:2b"
            )

        except Exception as e:
            print(f"[OllamaProvider] Unexpected error: {e}")
            return (
                "Something went wrong generating the answer. "
                "Please try again."
            )