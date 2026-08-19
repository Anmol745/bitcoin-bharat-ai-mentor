"""
GeminiLLMProvider — Production implementation
Uses Gemini 2.0 Flash via Google Generative AI SDK (free tier).

Contract: satisfies LLMProvider.generate_answer(prompt: dict) -> str

prompt keys consumed:
  - has_context  : bool        — fires honest fallback if False
  - system       : str         — MENTOR_SYSTEM_PROMPT from mentor_prompt.py
  - context      : str         — pre-built "[Source: X]\ntext" blocks
  - query        : str         — current user question
  - history      : list[dict]  — [{role, content}, ...] prior turns

All other keys (context_chunks, etc.) are intentionally ignored here —
this provider only needs what Gemini's API actually consumes.
"""

import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

from .base import LLMProvider
import config


# Safety settings — relaxed for an educational Bitcoin app.
# Default Gemini settings sometimes block financial/crypto content
# even when it's clearly educational. These settings prevent that.
_SAFETY_SETTINGS = {
    HarmCategory.HARM_CATEGORY_HATE_SPEECH:        HarmBlockThreshold.BLOCK_ONLY_HIGH,
    HarmCategory.HARM_CATEGORY_HARASSMENT:          HarmBlockThreshold.BLOCK_ONLY_HIGH,
    HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT:   HarmBlockThreshold.BLOCK_ONLY_HIGH,
    HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT:   HarmBlockThreshold.BLOCK_ONLY_HIGH,
}

_GENERATION_CONFIG = genai.GenerationConfig(
    temperature=0.2,        # Low = factual, grounded answers. Higher = more creative drift.
    top_p=0.9,
    max_output_tokens=1024,
)


class GeminiLLMProvider(LLMProvider):

    def __init__(self):
        if not config.GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY is not set. "
                "Add it to backend/.env and make sure python-dotenv loads it, "
                "or export it as an environment variable before starting the server."
            )

        genai.configure(api_key=config.GEMINI_API_KEY)

        self._model = genai.GenerativeModel(
            model_name=config.GEMINI_MODEL,
            generation_config=_GENERATION_CONFIG,
            safety_settings=_SAFETY_SETTINGS,
            system_instruction=self._build_system_instruction(),
        )

    # ── Public interface ────────────────────────────────────────────────

    def generate_answer(self, prompt: dict) -> str:
        """
        Entry point. Called by FastAPI → main.py with the dict
        returned by build_prompt() in mentor_prompt.py.
        """
        # Gate: retrieval found nothing confident → honest fallback
        if not prompt["has_context"]:
            return (
                "I don't have this in Bitcoin Bharat's material yet, so I "
                "won't guess. Try asking about money basics or Bitcoin "
                "fundamentals — that's what I can teach confidently today."
            )

        try:
            chat = self._model.start_chat(
                history=self._format_history(prompt.get("history", []))
            )

            user_message = self._build_user_message(prompt)
            response = chat.send_message(user_message)

            return self._extract_text(response)

        except Exception as e:
            return self._handle_error(e)

    # ── Private: message construction ──────────────────────────────────

    def _build_system_instruction(self) -> str:
        """
        Static part of the system prompt — who the model is and
        what its behavioural rules are.
        This is set once at model init and applies to all conversations.
        """
        return (
            "You are the Bitcoin Bharat AI Mentor — a patient, encouraging "
            "Bitcoin educator for beginners in India, not a trading advisor.\n\n"
            "Permanent rules:\n"
            "- Answer ONLY from the Bitcoin Bharat knowledge base provided in each message.\n"
            "- Do NOT use any Bitcoin knowledge from your training data.\n"
            "- If the provided context does not contain enough information, "
            "say so honestly. Never guess or hallucinate.\n"
            "- Be beginner-friendly. Use simple language, short sentences, "
            "and relatable Indian analogies where helpful.\n"
            "- Never give financial advice, price predictions, or investment guidance.\n"
            "- End responses with a natural, encouraging note where appropriate.\n"
            "- Always indicate which Bitcoin Bharat article the information came from.\n"
        )

    def _build_user_message(self, prompt: dict) -> str:
        """
        Builds the user turn message that gets sent to Gemini.

        This is WHERE retrieved chunks are injected into the prompt.

        prompt["context"] is already formatted by mentor_prompt.build_prompt() as:
            [Source: Article Title]
            chunk text

            [Source: Another Article]
            chunk text

        We wrap it with clear delimiters so Gemini treats it as
        authoritative source material, not part of the conversation.
        """
        return (
            f"BITCOIN BHARAT KNOWLEDGE BASE:\n"
            f"{'─' * 50}\n"
            f"{prompt['context']}\n"
            f"{'─' * 50}\n\n"
            f"Using ONLY the knowledge base above, please answer this question:\n"
            f"{prompt['query']}"
        )

    def _format_history(self, history: list[dict]) -> list[dict]:
        """
        Converts ConversationMemory's [{role, content}] format to
        Gemini's expected history format: [{role, parts: [text]}].

        Gemini requires:
          - role must be "user" or "model" (not "assistant")
          - content must be wrapped in parts: [{"text": "..."}]
          - history must be alternating user/model turns
        """
        formatted = []
        for turn in history:
            role = turn.get("role", "")
            content = turn.get("content", "")
            if not content:
                continue

            # Gemini uses "model" not "assistant"
            gemini_role = "model" if role == "assistant" else "user"
            formatted.append({
                "role": gemini_role,
                "parts": [{"text": content}],
            })

        return formatted

    # ── Private: response extraction ───────────────────────────────────

    def _extract_text(self, response) -> str:
        """
        Safely extracts text from Gemini response object.
        Handles blocked responses gracefully.
        """
        # Check if response was blocked by safety filters
        if not response.candidates:
            return (
                "I was unable to generate a response for that question. "
                "Please try rephrasing, or ask something else about Bitcoin basics."
            )

        candidate = response.candidates[0]

        # STOP = normal completion. Other reasons = truncated/blocked.
        finish_reason = getattr(candidate, "finish_reason", None)
        if finish_reason and finish_reason.name not in ("STOP", "MAX_TOKENS"):
            return (
                "My response was flagged unexpectedly. "
                "Try rephrasing your question about Bitcoin."
            )

        try:
            return response.text.strip()
        except ValueError:
            # response.text raises ValueError if content was blocked
            return (
                "I couldn't generate a response for that query. "
                "Please try a different question about Bitcoin."
            )

    # ── Private: error handling ─────────────────────────────────────────

    def _handle_error(self, error: Exception) -> str:
        """
        Maps known Gemini SDK exceptions to user-friendly messages.
        Never surfaces raw exception text to the frontend.
        """
        error_str = str(error).lower()
        print("ACTUAL GEMINI ERROR:", error)
        if "api_key" in error_str or "api key" in error_str or "permission" in error_str:
            return (
                "There's a problem with the Gemini API key. "
                "Check that GEMINI_API_KEY is correctly set in backend/.env."
            )

        if "quota" in error_str or "rate" in error_str or "429" in error_str:
            return (
                "The free Gemini API rate limit was reached. "
                "Please wait a moment and try again."
            )

        if "model" in error_str and "not found" in error_str:
            return (
                f"Gemini model '{config.GEMINI_MODEL}' was not found. "
                "Check GEMINI_MODEL in config.py."
            )

        if "deadline" in error_str or "timeout" in error_str:
            return (
                "Gemini took too long to respond. "
                "Please try again in a moment."
            )

        # Log unknown errors server-side but don't expose them to the user
        print(f"[GeminiLLMProvider] Unhandled error: {type(error).__name__}: {error}")
        return (
            "Something went wrong generating the answer. "
            "The backend has logged the error. Please try again."
        )