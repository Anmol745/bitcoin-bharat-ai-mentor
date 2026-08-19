import config
from embedding_providers import get_embedding_provider
from vector_store import VectorStore

TEST_QUERY = "hii"

def run_test():
    provider = get_embedding_provider(config.EMBEDDING_PROVIDER)
    store = VectorStore(config.CHROMA_PATH, config.COLLECTION_NAME)

    query_embedding = provider.embed(TEST_QUERY)
    results = store.query(query_embedding, top_k=3)

    print(f"Query: {TEST_QUERY}\n")

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results.get("distances", [[None] * len(documents)])[0]

    for i, (doc, meta, dist) in enumerate(zip(documents, metadatas, distances)):
        print(f"--- Result {i+1} ---")
        print(f"Source: {meta.get('source_title', 'unknown')} ({meta.get('source_file', 'unknown')})")
        if dist is not None:
            print(f"Distance score: {dist:.4f}")
        print(f"Chunk text:\n{doc}\n")

if __name__ == "__main__":
    run_test()