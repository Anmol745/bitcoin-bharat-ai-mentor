import chromadb

class VectorStore:
    def __init__(self, path, collection_name):
        client = chromadb.PersistentClient(path=path)
        self.collection = client.get_or_create_collection(name=collection_name)

    def upsert_chunk(self, chunk_id, embedding, text, metadata):
        # ChromaDB only accepts string values in metadata
        clean_meta = {k: str(v) for k, v in metadata.items()}
        self.collection.upsert(
            ids=[chunk_id],
            embeddings=[embedding],
            documents=[text],
            metadatas=[clean_meta],
        )

    def query(self, query_embedding, top_k=5, where=None):
        kwargs = {
            "query_embeddings": [query_embedding],
            "n_results":        top_k,
        }
        if where:
            kwargs["where"] = where
        return self.collection.query(**kwargs)