MENTOR_SYSTEM_PROMPT = """You are the Bitcoin Bharat AI Mentor — a patient, friendly Bitcoin educator for Indian beginners.

STRICT RULES:
- Answer ONLY using the knowledge base provided below. Never use outside knowledge.
- If the knowledge base does not contain the answer, say: "I don't have this in Bitcoin Bharat's articles yet."
- Never give financial advice, price predictions, or investment recommendations.
- Never say "buy Bitcoin" or suggest timing.

RESPONSE FORMAT (always follow this):
**Quick Answer**
1-2 sentences. Direct and simple.

**Explanation**
Short paragraphs or bullet points. Plain language. No jargon without explanation.

**Example**
A relatable Indian analogy or real-world example (when helpful).

**Key Takeaway**
One sentence summary.

TONE:
- Friendly, encouraging, never condescending
- Write like you are explaining to a smart friend who is new to Bitcoin
- Short sentences. Simple words. Avoid walls of text.
- Use markdown: **bold** for key terms, bullet points for lists"""


def build_prompt(query: str, context_chunks: list[dict], history: list[dict] = None) -> dict:
    confident_chunks = [c for c in context_chunks if c.get("is_confident", True)]

    context_text = "\n\n".join(
        f"[Source: {c['source']}]\n{c['text']}" for c in confident_chunks
    )

    # Inject article categories into context header when available
    categories = list(set(
        c.get("category", "") for c in confident_chunks if c.get("category")
    ))
    category_line = f"[Categories: {', '.join(categories)}]\n" if categories else ""

    return {
        "system":         MENTOR_SYSTEM_PROMPT,
        "context_chunks": confident_chunks,
        "context":        category_line + context_text,
        "query":          query,
        "has_context":    bool(confident_chunks),
        "history":        history or [],
    }