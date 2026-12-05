"""Embeddings (e5) et indexation dans ChromaDB."""
import sys
import time
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

MODEL_NAME = "intfloat/multilingual-e5-small"
DB_PATH = str(Path(__file__).resolve().parent.parent / "chroma_db")
COLLECTION = "cours"

_model = None
_client = None


def get_model() -> SentenceTransformer:
    """Charge le modèle une seule fois (le 1er lancement télécharge ~470 Mo)."""
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def get_collection():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=DB_PATH)
    return _client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def embed_passages(textes: list[str]) -> list[list[float]]:
    # e5 exige le préfixe "passage: " pour les documents
    return get_model().encode([f"passage: {t}" for t in textes],
                              normalize_embeddings=True, batch_size=32,
                              show_progress_bar=False).tolist()


def embed_query(question: str) -> list[list[float]]:
    # ... et le préfixe "query: " pour les questions
    return get_model().encode([f"query: {question}"], normalize_embeddings=True).tolist()


def is_indexed(doc_name: str) -> bool:
    res = get_collection().get(where={"doc": doc_name}, limit=1)
    return len(res["ids"]) > 0


def index_document(doc_name: str, chunks: list[dict]) -> float:
    """Indexe les chunks d'un document (remplace l'ancienne version). Retourne le temps en secondes."""
    col = get_collection()
    try:
        col.delete(where={"doc": doc_name})
    except Exception:
        pass
    t0 = time.time()
    for i in range(0, len(chunks), 64):  # par lots pour limiter la mémoire
        lot = chunks[i:i + 64]
        col.add(
            ids=[c["id"] for c in lot],
            documents=[c["text"] for c in lot],
            embeddings=embed_passages([c["text"] for c in lot]),
            metadatas=[{"doc": c["doc"], "page": c["page"], "page_end": c["page_end"]} for c in lot],
        )
    return time.time() - t0


if __name__ == "__main__":
    from src.chunking import chunk_pages
    from src.ingestion import extract_pages

    chemin = sys.argv[1] if len(sys.argv) > 1 else "data/raw/cours.pdf"
    nom = Path(chemin).stem
    chunks = chunk_pages(extract_pages(chemin), nom)
    duree = index_document(nom, chunks)
    print(f"{len(chunks)} chunks indexés en {duree:.1f} s (note ce temps pour ton rapport)")

    question = input("Pose une question sur ton cours : ")
    res = get_collection().query(query_embeddings=embed_query(question), n_results=3)
    for d, m, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        print(f"\n[distance {dist:.3f}] p.{m['page']}\n{d[:300]}...")