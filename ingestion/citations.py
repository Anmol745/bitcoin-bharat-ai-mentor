def build_citations(context_chunks: list[dict]) -> list[dict]:
    """
    Builds deduplicated citation list from retrieved chunks.
    Only includes chunks that passed the confidence threshold.
    Weak chunks are excluded from citations entirely.
    """
    counts = {}
    for chunk in context_chunks:
        if not chunk.get("is_confident", True):
            continue
        title = chunk.get("source", "Unknown source")
        counts[title] = counts.get(title, 0) + 1

    citations = [
        {"title": title, "chunks_used": count}
        for title, count in counts.items()
    ]
    citations.sort(key=lambda c: c["chunks_used"], reverse=True)
    return citations