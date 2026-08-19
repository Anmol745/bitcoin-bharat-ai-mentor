"""
embed_and_store.py — Updated for deep folder structure + rich metadata
"""

import config
from document_processor import chunk_markdown, load_articles
from embedding_providers import get_embedding_provider
from vector_store import VectorStore


def ingest_all_articles():
    provider = get_embedding_provider(config.EMBEDDING_PROVIDER)
    store    = VectorStore(config.CHROMA_PATH, config.COLLECTION_NAME)
    articles = load_articles(config.CONTENT_FOLDER)

    print(f"\nFound {len(articles)} article(s). Starting ingestion...\n")

    total_chunks   = 0
    skipped_chunks = 0

    for rel_path, title, text, metadata in articles:
        chunks = chunk_markdown(text, title)

        if not chunks:
            print(f"  WARNING: No chunks produced for {rel_path} — skipping")
            continue

        print(f"  {rel_path} → {len(chunks)} chunk(s)")

        for i, chunk in enumerate(chunks):
            # Chunk ID uses relative path — stable and unique across folders
            # Format: category/subcategory/filename.md-{i}
            chunk_id = f"{rel_path}-{i}"

            # Skip empty or near-empty chunks
            if len(chunk.split()) < 20:
                skipped_chunks += 1
                continue

            embedding = provider.embed(chunk)

            store.upsert_chunk(
                chunk_id=chunk_id,
                embedding=embedding,
                text=chunk,
                metadata=metadata,   # now includes category, level, pillar, etc.
            )
            total_chunks += 1

    print(f"\nDone.")
    print(f"  Chunks stored:  {total_chunks}")
    print(f"  Chunks skipped: {skipped_chunks}")
    print(f"  Articles:       {len(articles)}")


if __name__ == "__main__":
    ingest_all_articles()