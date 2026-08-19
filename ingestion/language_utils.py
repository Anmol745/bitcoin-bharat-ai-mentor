"""
language_utils.py
Detects Hindi/Hinglish queries and translates them to English for retrieval.
No paid API needed — dictionary-based translation for common Bitcoin queries.
"""

HINDI_SIGNALS = [
    "kya", "hai", "hota", "hoti", "kaise", "kyun", "kyunki",
    "mujhe", "mera", "meri", "mere", "batao", "bataiye", "samjhao",
    "kaisa", "kab", "kahaan", "kaun", "kuch", "bahut", "aur",
    "nahi", "matlab", "paisa", "paise",
    "bitcoin", "wallet", "seed", "mining",
    "kya hota", "kya hai", "kaise kaam",
]


def detect_language(text: str) -> str:
    """
    Returns 'hi' for Hindi/Hinglish, 'en' for English.
    """
    lower = text.lower()
    words = lower.split()
    matches = sum(1 for w in words if w in HINDI_SIGNALS)
    has_devanagari = any('\u0900' <= c <= '\u097F' for c in text)

    if has_devanagari or matches >= 1:
        return "hi"
    return "en"


QUICK_TRANSLATIONS = {
    "bitcoin kya hai":         "what is bitcoin",
    "wallet kya hota hai":     "what is a bitcoin wallet",
    "seed phrase kya hai":     "what is a seed phrase",
    "mining kya hai":          "what is bitcoin mining",
    "halving kya hota hai":    "what is bitcoin halving",
    "self custody kya hai":    "what is self custody",
    "private key kya hai":     "what is a private key",
    "lightning network kya":   "what is lightning network",
    "bitcoin legal hai":       "is bitcoin legal in india",
    "bitcoin kaise kharidein": "how to buy bitcoin in india",
    "blockchain kya hai":      "what is blockchain",
    "node kya hai":            "what is a bitcoin node",
    "proof of work kya hai":   "what is proof of work",
    "exchange kya hai":        "what is a bitcoin exchange",
    "scam kaise pehchane":     "how do i spot a bitcoin scam",
}


def translate_to_english(query: str) -> str:
    """
    Translates common Hindi/Hinglish Bitcoin questions to English for retrieval.
    Dictionary-based — no LLM call, instant, free.
    Falls back to the original query if no match is found.
    """
    q = query.lower().strip()
    for hindi, english in QUICK_TRANSLATIONS.items():
        if hindi in q:
            return english
    return query