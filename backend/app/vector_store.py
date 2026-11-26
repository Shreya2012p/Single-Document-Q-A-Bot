import hashlib
import chromadb
from chromadb.utils import embedding_functions
from app import config

class VectorStore:
    def __init__(self):
        self.client=chromadb.PersistentClient(path=config.CHROMA_DIR)
        self.embedding_fn=embedding_functions.SentenceTransformerEmbeddingFunction(model_name=config.EMBEDDING_MODEL)
        self.collection=self.client.get_or_create_collection(name=config.COLLECTION_NAME,
            embedding_function=self.embedding_fn, metadata={"hnsw:space":"cosine"})
    def replace_document(self, filename: str, chunks: list[dict]) -> str:
        if not chunks: raise ValueError("No readable text found. Scanned PDFs require OCR.")
        doc_id=hashlib.sha256((filename+chunks[0]["text"]).encode()).hexdigest()[:16]
        old=self.collection.get()
        if old and old.get("ids"): self.collection.delete(ids=old["ids"])
        ids=[f"{doc_id}-{i}" for i in range(len(chunks))]
        metas=[{"document_id":doc_id,"filename":filename,"page":c["page"] or 0} for c in chunks]
        self.collection.add(ids=ids,documents=[c["text"] for c in chunks],metadatas=metas)
        return doc_id
    def retrieve(self, question: str, top_k: int, document_id: str|None=None):
        count=self.collection.count()
        if not count: return []
        where={"document_id":document_id} if document_id else None
        r=self.collection.query(query_texts=[question],n_results=min(top_k,count),where=where,
            include=["documents","metadatas","distances"])
        docs=r["documents"][0] or []; metas=r["metadatas"][0] or []
        ds=r["distances"][0] or []; ids=r["ids"][0] or []
        return [{"id":ids[i],"text":docs[i],"metadata":metas[i],"distance":float(ds[i])} for i in range(len(docs))]
    def delete_document(self, doc_id: str):
        r=self.collection.get(where={"document_id":doc_id}); ids=r.get("ids") or []
        if ids: self.collection.delete(ids=ids)
        return len(ids)
    def count(self): return self.collection.count()
