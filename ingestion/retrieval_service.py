"""
retrieval_service.py — Updated to support metadata filtering
"""

import config
from embedding_providers import get_embedding_provider
from vector_store import VectorStore

_provider = get_embedding_provider(config.EMBEDDING_PROVIDER)
_store    = VectorStore(config.CHROMA_PATH, config.COLLECTION_NAME)


def retrieve_context(
    query:        str,
    top_k:        int  = 3,
    level_filter: list = None,   # e.g. ["beginner"] or ["beginner", "intermediate"]
    category:     str  = None,   # e.g. "01-foundations"
) -> list[dict]:
    """
    Retrieves top_k relevant chunks for a query.
    Optional filters: level, category (both stored as ChromaDB metadata).
    """
    query_embedding = _provider.embed(query)

    # Build ChromaDB where clause if filters provided
    where = None
    if level_filter or category:
        conditions = []
        if level_filter:
            conditions.append({"level": {"$in": level_filter}})
        if category:
            conditions.append({"category": {"$eq": category}})

        where = {"$and": conditions} if len(conditions) > 1 else conditions[0]

    results = _store.query(
        query_embedding,
        top_k=top_k,
        where=where,
    )

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results.get("distances", [[None] * len(documents)])[0]

    structured = []
    for doc, meta, dist in zip(documents, metadatas, distances):
        is_confident = dist is None or dist < config.CONFIDENCE_THRESHOLD
        structured.append({
            "source":       meta.get("source_title", "Unknown"),
            "source_path":  meta.get("source_path", ""),
            "category":     meta.get("category", ""),
            "subcategory":  meta.get("subcategory", ""),
            "level":        meta.get("level", "beginner"),
            "text":         doc,
            "score":        dist,
            "is_confident": is_confident,
        })

    return structured