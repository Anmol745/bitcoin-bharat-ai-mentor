"""
Query Logger — Step 11
Appends one JSONL record per chat turn to logs/query_log.jsonl.
Lightweight, no external dependencies beyond stdlib.
Future analytics dashboard reads this file directly.
"""

import json
import os
from datetime import datetime, timezone


# Log file lives at project root → logs/query_log.jsonl
# Resolved relative to this file's location (ingestion/), so go up one level.
_LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "logs")
_LOG_FILE = os.path.join(_LOG_DIR, "query_log.jsonl")


def _ensure_log_dir():
    os.makedirs(_LOG_DIR, exist_ok=True)


def log_query(
    session_id: str,
    query: str,
    answer: str,
    retrieved_chunks: list[dict],
    citations: list[dict],
    history_length: int,
):
    """
    Appends one log record to query_log.jsonl.

    Parameters match exactly what main.py already has in scope
    after the chat() function runs — no new data needs to be computed.

    Record shape:
    {
        "timestamp":       ISO-8601 UTC string,
        "session_id":      str,
        "query":           str,
        "answer":          str,
        "history_length":  int,
        "best_score":      float | null,   ← lowest distance = strongest match
        "fallback":        bool,            ← True if system said "I don't know"
        "retrieved": [
            {"source": str, "score": float | null}
        ],
        "citations": [
            {"title": str, "chunks_used": int}
        ]
    }
    """
    _ensure_log_dir()

    # Best score = lowest Chroma distance (most similar chunk)
    scores = [
        c["score"] for c in retrieved_chunks
        if c.get("score") is not None
    ]
    best_score = min(scores) if scores else None

    # Detect fallback responses — LocalLLMProvider uses this phrase
    fallback = "I don't have this in Bitcoin Bharat" in answer

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id,
        "query": query,
        "answer": answer,
        "history_length": history_length,
        "best_score": best_score,
        "fallback": fallback,
        "retrieved": [
            {"source": c.get("source", "unknown"), "score": c.get("score")}
            for c in retrieved_chunks
        ],
        "citations": citations,
    }

    with open(_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")