import re
from .base import LLMProvider


class LocalLLMProvider(LLMProvider):
    """
    Extractive, not generative. Operates on the structured chunk list
    directly — no string-splitting on ambiguous separators.
    """

    def generate_answer(self, prompt: dict) -> str:
        if not prompt["has_context"]:
            return (
                "I don't have this in Bitcoin Bharat's material yet, so I "
                "won't guess. Try asking about money basics or Bitcoin "
                "fundamentals — that's what I can teach confidently today."
            )

        chunks = prompt["context_chunks"]  # list of {"source", "text", "score"}
        primary_text = self._clean(chunks[0]["text"])

        direct_answer = self._extract_direct_answer(primary_text)
        explanation = self._extract_explanation(primary_text)
        example = self._find_example([self._clean(c["text"]) for c in chunks])
        takeaway = self._extract_takeaway(
            [self._clean(c["text"]) for c in chunks]
        )

        response = f"**Quick Answer**\n{direct_answer}\n\n"
        response += f"**Explanation**\n{explanation}\n\n"

        if example:
            response += f"**Example**\n{example}\n\n"

        if takeaway:
            response += f"**Key Takeaway**\n{takeaway}\n\n"

        response += "*Sourced from Bitcoin Bharat's verified articles.*"

        return response

    def _clean(self, text: str) -> str:
        """Strips markdown headers (##) and collapses extra blank lines."""
        text = re.sub(
            r"^##?\s*.+$", "", text, flags=re.MULTILINE
        )  # remove header lines
        text = re.sub(r"\n{2,}", "\n", text)  # collapse multiple blank lines
        return text.strip()

    def _sentences(self, text: str) -> list[str]:
        if not text:
            return []

        parts = re.split(r"(?<=[.!?])\s+", text)
        return [p.strip() for p in parts if p.strip()]

    def _extract_direct_answer(self, text: str) -> str:
        sentences = self._sentences(text)
        return sentences[0] if sentences else "See explanation below."

    def _extract_explanation(self, text: str) -> str:
        sentences = self._sentences(text)
        return " ".join(sentences[1:3]) if len(sentences) > 1 else ""

    def _find_example(self, texts: list[str]) -> str:
        keywords = [
            "imagine",
            "for example",
            "think of",
            "like a",
            "comparable to",
        ]

        for text in texts:
            if not text:
                continue

            lower = text.lower()

            for kw in keywords:
                if kw in lower:
                    for sentence in self._sentences(text):
                        if kw in sentence.lower():
                            return sentence

        return ""

    def _extract_takeaway(self, texts: list[str]) -> str:
        for text in texts:
            if not text:
                continue

            sentences = self._sentences(text)

            if sentences:
                # Heuristic: takeaway-style chunks tend to be short,
                # conclusive standalone sections.
                if len(sentences[0].split()) > 4:
                    return sentences[0]

        return ""