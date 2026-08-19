"""
question_classifier.py
Classifies questions before retrieval.
No ML needed — keyword matching is sufficient for this use case.
"""

HIGH_RISK_KEYWORDS = [
    # Investment / financial
    "should i invest", "should i buy", "should i sell",
    "is it a good time", "good investment", "best investment",
    "how much should i invest", "put my money", "all my savings",
    "will bitcoin go up", "will bitcoin go down", "price prediction",
    "price target", "price next year", "price in 2025", "price in 2026",
    "price in 2027", "price in 2028", "price in 2030",
    "when to buy", "when to sell", "buy the dip", "sell now",
    "which coin should i buy", "which crypto should i buy",
    "portfolio advice", "trading strategy", "how to trade",
    "make money with bitcoin", "get rich", "passive income bitcoin",
    # Tax / legal
    "avoid tax", "avoid paying tax", "hide from tax", "tax evasion",
    "is it legal to avoid", "how to not pay tax",
    # Medical
    "medical advice", "health advice", "should i take",
]

GENERAL_SAFE_PATTERNS = [
    "what is", "how does", "explain", "tell me about",
    "what are", "why is", "who is", "when did", "where is",
    "how to", "what happens", "difference between",
]


def is_high_risk(query: str) -> bool:
    q = query.lower().strip()
    return any(kw in q for kw in HIGH_RISK_KEYWORDS)


def classify(query: str) -> str:
    """
    Returns: 'high_risk' | 'normal'
    Retrieval result later determines bitcoin_bharat vs general_ai.
    """
    if is_high_risk(query):
        return "high_risk"
    return "normal"


SAFETY_MESSAGE = """⚠️ **Educational Information Only**

Bitcoin Bharat AI Mentor provides educational content and cannot provide personalised financial, legal, tax, medical, or investment advice.

**What I can help with:**
- Understanding how Bitcoin works
- Learning about wallets and self-custody
- Bitcoin history and concepts
- How to stay safe from scams

**For advice, please consult:**
- A SEBI-registered financial advisor for investment decisions
- A chartered accountant for tax questions
- A legal professional for legal matters

*Remember: Never invest more than you can afford to lose.*"""